import asyncio
import struct
import time
from datetime import datetime

import pyodbc
from azure.identity import DefaultAzureCredential

from clara_ai.api_utils.custom_exceptions import InvalidOperationException
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from rag_app.configs.env_config import ENVIRONMENT

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class DBUtility:

    def __init__(
        self,
        params_limit: int,
        req_env: str,
        api_version: str,
        db_details: dict,
        db_username: str,
        db_password: str,
    ):
        self.db_username = db_username
        self.db_password = db_password
        self.db_details = db_details
        self.params_limit = params_limit
        self.req_env = req_env
        self.api_version = api_version
        driver = "{ODBC Driver 17 for SQL Server}"
        self._token_obj = None
        self._token_attr = None
        if ENVIRONMENT == "local":
            self.conn_str = f"DRIVER={driver};SERVER=tcp:{self.db_details.get('db_server')};PORT={self.db_details.get('port')};DATABASE={self.db_details.get('db_name') };UID={self.db_username};PWD={self.db_password}"
        else:
            self.conn_str = f"Driver={driver};SERVER={self.db_details.get('db_server')};DATABASE={self.db_details.get('db_name')  }"

    def get_token_attr(self) -> dict:
        if ENVIRONMENT == "local":
            return None
        if not self._token_obj or self._token_obj.expires_on < int(
            time.time()
        ):
            self._token_obj = DefaultAzureCredential().get_token(
                "https://database.windows.net/.default"
            )  #
            token_str = self._token_obj.token.encode("UTF-16-LE")
            token_struct = struct.pack(
                f"<I{len(token_str)}s", len(token_str), token_str
            )
            SQL_COPT_SS_ACCESS_TOKEN = 1256
            self._token_attr = {SQL_COPT_SS_ACCESS_TOKEN: token_struct}
            return self._token_attr
        else:
            return self._token_attr

    def insert_error_log(
        self,
        rest_id,
        user_id,
        partition_key,
        error_type,
        error_details,
        error_class=None,
        error_trace=None,
        request_url=None,
        user_msg=None,
    ):

        sql_query = """  
        INSERT INTO [dbo].[Error_Log] (
            [user_id], [partition_key], [error_type], [error_details], [error_class], [error_trace],
            [request_url], [user_msg], [req_env], [api_version], [rest_id]
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)  
        """
        try:
            with pyodbc.connect(
                self.conn_str, attrs_before=self.get_token_attr()
            ) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        sql_query,
                        (
                            user_id,
                            partition_key,
                            error_type,
                            error_details,
                            error_class,
                            error_trace,
                            request_url,
                            user_msg,
                            self.req_env,
                            self.api_version,
                            rest_id,
                        ),
                    )
                    conn.commit()
        except Exception as e:
            logger.error("error occurred", exc_info=e)

    def insert_multiple_records(
        self,
        table: str,
        column_values_dict: dict[
            str, list[int | str | bool | datetime | None]
        ],
    ):
        """Inserts multiple row items in batch, because inserting all rows together is not possible due to
        parameter limit in pyodbc.
        Supports below column value type:
        int, str, bool, datetime
        """
        row_len: int = 0
        for key in column_values_dict:
            if row_len == 0:
                row_len = len(column_values_dict[key])
            if row_len != len(column_values_dict[key]):
                raise InvalidOperationException("Unequal values for columns")

        column_list = list(column_values_dict.keys())
        col_len = len(column_list)
        value_list = []
        insert_start_index = 0
        query_template = f"""INSERT INTO {table} ({', '.join(column_list)}) VALUES ({','.join(('?', ) * col_len)});"""
        with pyodbc.connect(
            self.conn_str, attrs_before=self.get_token_attr()
        ) as conn:
            try:
                while insert_start_index < row_len:
                    insertable_row_count = min(
                        (
                            self.params_limit // col_len,
                            row_len - insert_start_index,
                        )
                    )
                    for i in range(
                        insert_start_index,
                        insert_start_index + insertable_row_count,
                    ):
                        for key in column_values_dict:
                            value_list.append(column_values_dict[key][i])
                    query = "\n".join(
                        (query_template,) * insertable_row_count
                    )
                    with conn.cursor() as cursor:
                        cursor.execute(query, value_list)
                    insert_start_index += insertable_row_count
                    value_list.clear()
                conn.commit()
            except Exception as e:
                logger.error("error occurred", exc_info=e)
                conn.rollback()
                raise e

    def connect(self):
        return self.ScriptExecutor(self)

    def execute(
        self, script: str, *params: str | int | bool | datetime | None
    ) -> "ScriptExecutor":
        """Executes the script and returns a ScriptExecutor object
        which then can be used to
        call commit() , fetchall() or fetchone()
        or
        can be used to execute more scripts with same opened
        connection and cursor e.g.
        se = db.execute("<SELECT QUERY>")
        results = se.fetchall()
        se.excute("<UPDATE or INSERT QUERY which may need results>").commit()

        WARNING: DO NOT save the ScriptExecutor object
        to a variable in module otherwise
        connection will remain open for entire life cycle of application.
        If at all ScriptExecutor object needs to be created at module level,
        close the connection using se.close().
        """
        se = self.ScriptExecutor(self)
        se.execute(script, *params)
        return se

    # async def execute_async(
    #     self, script: str, *params: str | int | bool | datetime | None
    # ) -> "ScriptExecutor":
    #     se = self.ScriptExecutor(self)
    #     await se.execute_async(script, *params)
    #     return se

    def executemany(self, script: str, params) -> "ScriptExecutor":
        se = self.ScriptExecutor(self)
        se.executemany(script, params)
        return se

    class ScriptExecutor:

        def __init__(self, db: "DBUtility"):
            self._db = db
            # # PyODBC uses connection pool by default,
            # # so this will not create new connection always
            # # will only create connection for the first time
            # # then will retrieve the from connection pool
            self.conn: pyodbc.Connection = pyodbc.connect(
                self._db.conn_str, attrs_before=self._db.get_token_attr()
            )
            self.cursor: pyodbc.Cursor = self.conn.cursor()
            self._event_loop: asyncio.AbstractEventLoop = None

        def __del__(self):
            self.close()

        def close(self):
            """Calls close method on connection and cursor objects
            if not already closed. This doesn't close the connection
            completely, just brings it back to connection pool.
            """
            try:
                if hasattr(self.cursor, "connection"):
                    self.cursor.close()
                if not self.conn.closed:
                    self.conn.close()
            except Exception as e:
                logger.error(
                    "Error closing the connection",
                    exc_info=e
                )

        def execute(self, script, *params: str | int | bool | datetime | None):
            try:
                self.cursor.execute(script, *params)
                return self
            except Exception as e:
                self.conn.rollback()
                logger.error(
                    f"Error executing db script | script: ```{script}```| params: ```{params}```",
                    exc_info=e,
                )
                raise e

        # async def execute_async(
        #     self, script, *params: str | int | bool | datetime | None
        # ):
        #     # # TODO: Async applied just on execute, fetchall, fetchone and commit to make
        #     # # caller awaitable for now.
        #     # # But whole connection creation till data fetching needs to be
        #     # # made async using aioodbc
        #     if not self._event_loop: self._event_loop = asyncio.get_event_loop()
        #     try:
        #         await self._event_loop.run_in_executor(
        #             None, self.cursor.execute, script, *params
        #         )
        #         return self
        #     except Exception as e:
        #         await self._event_loop.run_in_executor(None, self.conn.rollback)
        #         log.error(
        #             f"Error executing db script | script: ```{script}```| params: ```{params}```",
        #             exc_info=e,
        #         )
        #         raise e

        def commit(self):
            try:
                self.conn.commit()
                return self
            except Exception as e:
                self.conn.rollback()
                logger.error(
                    "Error committing db script",
                    exc_info=e,
                )
                raise e

        # async def async_commit(self):
        #     try:
        #         await self._event_loop.run_in_executor(None, self.conn.commit)
        #         return self
        #     except Exception as e:
        #         await self._event_loop.run_in_executor(None, self.conn.rollback)
        #         log.error(
        #             "Error committing db script", exc_info=e
        #         )
        #         raise e

        def fetchall(self):
            try:
                return self.cursor.fetchall()
            except Exception as e:
                self.conn.rollback()
                logger.error(
                    "Error fetching all records",
                    exc_info=e,
                )
                raise e

        # async def async_fetchall(self):
        #     try:
        #         return await self._event_loop.run_in_executor(None, self.cursor.fetchall)
        #     except Exception as e:
        #         self.conn.rollback()
        #         log.error(
        #             "Error fetching all records", exc_info=e
        #         )
        #         raise e

        def fetchone(self):
            try:
                return self.cursor.fetchone()
            except Exception as e:
                self.conn.rollback()
                logger.error(
                    "Error fetching all records",
                    exc_info=e,
                )
                raise e

        # async def async_fetchone(self):
        #     try:
        #         return await self._event_loop.run_in_executor(None, self.cursor.fetchone)
        #     except Exception as e:
        #         self.conn.rollback()
        #         log.error(
        #             "Error fetching all records", exc_info=e
        #         )
        #         raise e

        def rollback(self):
            try:
                self.conn.rollback()
            except Exception as e:
                logger.error(
                    "Rolling back db change failed",
                    exc_info=e,
                )
                raise e

        def executemany(
            self,
            script,
            params_list: list[tuple[str | int | bool | datetime | None, ...]],
        ):
            try:
                self.cursor.executemany(script, params_list)
                return self
            except Exception as e:
                self.conn.rollback()
                logger.error(
                    "Error executing db script | script: | params:  ",
                    exc_info=e,
                )
                raise e