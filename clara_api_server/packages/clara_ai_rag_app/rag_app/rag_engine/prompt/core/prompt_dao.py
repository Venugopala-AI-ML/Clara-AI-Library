import traceback

from clara_ai.api_utils.custom_exceptions import DataBaseException
from rag_app.rag_engine.prompt.core.prompt_dto import PromptDTO
from rag_app.utilities.database import DBUtility


class PromptDAO:

    def __init__(self, db: DBUtility):
        self._db = db

    def fetch_prompts(self, application_id: int, prompt_names: list[str]):
        """Fetches multiple prompts from the database based on the given application ID and list of prompt names.

        Args:
            application_id (int): The ID of the application (mandatory).
            prompt_names (list): A list of prompt names.

        Returns:
            list: A list of PromptDTO objects containing the prompt details if found, otherwise an empty list.

        Raises:
            ValueError: If the application ID is not provided.
            DataBaseException: If there is an error while fetching the prompts from the database.

        """
        if not application_id:
            raise ValueError("Application ID is mandatory.")

        placeholders = ', '.join(['?'] * len(prompt_names))
        sql_query = f"""SELECT *
                        FROM [prompt_library].[Prompt_Library]
                        WHERE PromptName IN ({placeholders})
                        AND ApplicationId=?"""

        try:
            result = self._db.execute(
                sql_query, (*prompt_names, application_id)
            ).fetchall()

            prompts = [
                PromptDTO(row[0], row[1], row[2], row[3], row[4])
                for row in result
            ]
            return prompts

        except Exception as e:
            raise DataBaseException(
                "Failed to fetch prompts from the database.",
                e,
                traceback.format_exc()
            )
            
    def fetch_prompt(self, application_id: int, prompt_name: str):
        """Fetches a prompt from the database based on the given application ID and prompt name.

        Args:
            application_id (int): The ID of the application.
            prompt_name (str): The name of the prompt.

        Returns:
            PromptDTO: An object containing the prompt details if found, otherwise None.

        Raises:
            ValueError: If the application ID is not provided.
            DataBaseException: If there is an error while fetching the prompt from the database.

        """
        if not application_id:
            raise ValueError("Application ID is mandatory.")

        sql_query = """SELECT *
                       FROM [prompt_library].[Prompt_Library]
                       WHERE PromptName=? 
                       AND ApplicationId=?"""

        try:
            result = self._db.execute(
                sql_query, (prompt_name, application_id)
            ).fetchone()

            if result:
                return PromptDTO(
                    result[0], result[1], result[2], result[3], result[4]
                )
            else:
                return None

        except Exception as e:
            raise DataBaseException(
                "Failed to fetch prompt from the database.",
                e,
                traceback.format_exc()
            )

    def insert_prompt(self, prompt_dto: PromptDTO):
        """Inserts a new prompt into the prompt library database.

        Args:
            prompt_dto (PromptDTO): Data transfer object containing the prompt details to be inserted.

        Returns:
            bool: True if the prompt was successfully inserted, False otherwise.

        Raises:
            DataBaseException: If there is an error while inserting the prompt into the database.

        """
        sql_query = """insert into [prompt_library].[Prompt_Library]
                       (PromptId, ApplicationId, PromptName,
                        PromptDetail, PromptParameters)
                       values (?, ?, ?, ?, ?)"""

        try:
            self._db.execute(
                sql_query,
                (
                    prompt_dto.prompt_id,
                    prompt_dto.application_id,
                    prompt_dto.prompt_name,
                    prompt_dto.prompt_details,
                    prompt_dto.prompt_parameters
                )
            ).commit()
            return True

        except Exception as e:
            raise DataBaseException(
                "Failed to insert prompt into the database.",
                e,
                traceback.format_exc()
            )

    def update_prompt(self, prompt_dto: PromptDTO):
        """Updates an existing prompt in the prompt library database.

        Args:
            prompt_dto (PromptDTO): Data transfer object containing the prompt details to be updated.

        Returns:
            bool: True if the update was successful, False otherwise.

        Raises:
            DataBaseException: If there is an error while updating the prompt in the database.

        """
        sql_query = """update [prompt_library].[Prompt_Library]
                       set PromptDetail = ?, PromptParameters = ?
                       where ApplicationId = ? and PromptName = ?"""

        try:
            self._db.execute(
                sql_query,
                (
                    prompt_dto.prompt_details,
                    prompt_dto.prompt_parameters,
                    prompt_dto.application_id,
                    prompt_dto.prompt_name
                )
            ).commit()
            return True

        except Exception as e:
            raise DataBaseException(
                "Failed to update prompt in the database.",
                e,
                traceback.format_exc()
            )

    def delete_prompt(self, application_id: int, prompt_name: str):
        """Deletes a prompt from the prompt library based on the given application ID and prompt name.

        Args:
            application_id (int): The ID of the application to which the prompt belongs.
            prompt_name (str): The name of the prompt to be deleted.

        Returns:
            bool: True if the prompt was successfully deleted, False otherwise.

        Raises:
            DataBaseException: If there is an error while deleting the prompt from the database.

        """
        sql_query = """DELETE FROM [prompt_library].[Prompt_Library]
                       WHERE PromptName = ?
                       AND ApplicationId = ?"""

        try:
            self._db.execute(
                sql_query,
                (prompt_name, application_id)
            ).commit()
            return True

        except Exception as e:
            raise DataBaseException(
                "Failed to delete prompt from the database.",
                e,
                traceback.format_exc()
            )
