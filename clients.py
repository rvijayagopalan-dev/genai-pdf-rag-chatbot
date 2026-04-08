# clients.py - Azure client management following SRP
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from openai import AzureOpenAI
from config import Config

class AzureClients:
    """Manages Azure service clients."""
    
    def __init__(self):
        self.search_client = SearchClient(
            endpoint=Config.AZURE_SEARCH_ENDPOINT,
            index_name=Config.INDEX_NAME,
            credential=AzureKeyCredential(Config.AZURE_SEARCH_API_KEY)
        )
        
        self.openai_client = AzureOpenAI(
            api_key=Config.AZURE_OPENAI_API_KEY,
            api_version="2024-02-01",
            azure_endpoint=Config.AZURE_OPENAI_ENDPOINT
        )