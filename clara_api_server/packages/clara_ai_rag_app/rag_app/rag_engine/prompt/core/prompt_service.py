from rag_app.rag_engine.prompt.core.prompt_dao import PromptDAO
from rag_app.rag_engine.prompt.core.prompt_dto import PromptDTO


class PromptService:

    def __init__(self, prompt_dao: PromptDAO):
        self.prompt_dao = prompt_dao

    def fetch_prompts(self, application_id: int, prompt_names: list[str]):
        """Fetches prompts based on the given application ID and list of prompt names.

        Args:
            application_id (int): The ID of the application for which prompts are to be fetched.
            prompt_names (list[str]): A list of prompt names to be fetched.

        Returns:
            list: A list of prompts fetched from the data access object.

        """
        return self.prompt_dao.fetch_prompts(application_id, prompt_names)

    def get_prompt(self, application_id: int, prompt_name: str):
        """Retrieve a prompt based on the application ID and prompt name.

        Args:
            application_id (int): The ID of the application.
            prompt_name (str): Theproxy name of the prompt to retrieve.

        Returns:
            The prompt data fetched by the prompt DAO.

        """
        return self.prompt_dao.fetch_prompt(application_id, prompt_name)

    def add_prompt(self, prompt_dto: PromptDTO):
        """Adds a new prompt to the database.

        Args:
            prompt_dto (PromptDTO): The data transfer object containing the prompt details.

        Returns:
            The result of the insert operation from the prompt DAO.

        """
        return self.prompt_dao.insert_prompt(prompt_dto)

    def update_prompt(self, prompt_dto: PromptDTO):
        """Updates an existing prompt in the database.

        Args:
            prompt_dto (PromptDTO): The data transfer object containing the updated prompt information.

        Returns:
            bool: True if the update was successful, False otherwise.

        """
        return self.prompt_dao.update_prompt(prompt_dto)

    def delete_prompt(self, application_id: int, prompt_name: str):
        """Deletes a prompt associated with a given application ID and prompt name.

        Args:
            application_id (int): The ID of the application to which the prompt belongs.
            prompt_name (str): The name of the prompt to be deleted.

        Returns:
            bool: True if the prompt was successfully deleted, False otherwise.

        """
        return self.prompt_dao.delete_prompt(application_id, prompt_name)
