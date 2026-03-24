from agents_apis.common_dto import StatusMessageData
from agents_apis.utilities.web_scraper import scraper_code
from agents_apis.web_scraper.code_interpreter_plugin.web_scraper_plugin import (
    execute_web_scraper_code,
)
from agents_apis.web_scraper.web_scraper_dto import WebScraperRequestDTO


class WebScraperService:

    async def process(
        self,
        request_obj: WebScraperRequestDTO,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
        try:
            logger.info("Update code to scrape given input url [START]")
            formatted_code = scraper_code % (request_obj.url)
            logger.info("Update code to scrape given input url [END]")
        except Exception as e:
            logger.error(
                f"Error while creating code for execution. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            return

        await execute_web_scraper_code(
            request_obj.id,
            rest_id,
            logger,
            formatted_code,
            endpoint=request_obj.container_app_session_pool_endpoint,
            account_url=request_obj.blob_config.endpoint,
            account_key=request_obj.blob_config.api_key,
            output_container=request_obj.blob_config.output_blob_container,
            status_message=status_message,
            send_status_update=request_obj.send_status_update,
            use_amqp_over_websockets=use_amqp_over_websockets,
            namespace=request_obj.service_bus_config.fully_qualified_namespace,
            topic_name=request_obj.service_bus_config.topic_name,
            status_message_application_properties=request_obj.status_message_application_properties,
        )
