"""
LangChain configuration and initialization for the Educator Administrative Assistant
"""
import os
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.prompts import PromptTemplate, ChatPromptTemplate
from langchain.schema import BaseOutputParser
from langchain.memory import ConversationBufferMemory
from langchain.agents import AgentType, initialize_agent, Tool
from langchain.tools import BaseTool
from langchain.callbacks import StreamingStdOutCallbackHandler
from pydantic import BaseModel, Field

from app.config import settings


class LangChainConfig:
    """Configuration class for LangChain components"""
    
    def __init__(self):
        self.llm = self._initialize_llm()
        self.embeddings = self._initialize_embeddings()
        self.memory = self._initialize_memory()
        
    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the main LLM"""
        return ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.1,  # Low temperature for consistent administrative tasks
            openai_api_key=settings.openai_api_key,
            streaming=True,
            callbacks=[StreamingStdOutCallbackHandler()]
        )
    
    def _initialize_embeddings(self) -> OpenAIEmbeddings:
        """Initialize embeddings for similarity search"""
        return OpenAIEmbeddings(
            openai_api_key=settings.openai_api_key,
            model="text-embedding-3-small"
        )
    
    def _initialize_memory(self) -> ConversationBufferMemory:
        """Initialize conversation memory"""
        return ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="output"
        )


class AdministrativeTaskInput(BaseModel):
    """Base input model for administrative tasks"""
    educator_id: int = Field(description="ID of the educator requesting the task")
    task_type: str = Field(description="Type of administrative task")
    parameters: Dict[str, Any] = Field(description="Task-specific parameters")


class AdministrativeTaskOutput(BaseModel):
    """Base output model for administrative tasks"""
    success: bool = Field(description="Whether the task was completed successfully")
    result: Dict[str, Any] = Field(description="Task result data")
    message: str = Field(description="Human-readable message about the task")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class AdministrativeTool(BaseTool):
    """Base class for administrative tools"""
    
    name: str = Field(default="", description="Tool name")
    description: str = Field(default="", description="Tool description")
    
    def _run(self, query: str) -> str:
        """Execute the tool"""
        raise NotImplementedError("Tool must implement _run method")
    
    async def _arun(self, query: str) -> str:
        """Async execution of the tool"""
        raise NotImplementedError("Tool must implement _arun method")


# Global LangChain configuration instance
langchain_config = LangChainConfig()


# Common prompt templates
SCHEDULING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an intelligent scheduling assistant for educators. Your role is to help educators manage their meetings, office hours, and other scheduling tasks efficiently.

Available context:
- Educator: {educator_name} from {department}
- Current time: {current_time}
- Existing meetings: {existing_meetings}

Your responsibilities:
1. Analyze scheduling requests and suggest optimal meeting times
2. Check for conflicts with existing meetings
3. Consider educator preferences and constraints
4. Provide clear, actionable scheduling recommendations

Always prioritize educator availability and minimize conflicts."""),
    ("human", "{input}")
])

RECORD_KEEPING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an intelligent record-keeping assistant for educators. Your role is to help educators maintain accurate administrative records including attendance, grades, communications, and other important data.

Available context:
- Educator: {educator_name}
- Course: {course_code} (if applicable)
- Record type: {record_type}

Your responsibilities:
1. Process and validate administrative data
2. Suggest improvements for record accuracy
3. Identify potential compliance issues
4. Generate summaries and insights from records

Always ensure data accuracy and compliance with educational standards."""),
    ("human", "{input}")
])

COMPLIANCE_REPORTING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an intelligent compliance reporting assistant for educators. Your role is to help educators generate accurate, comprehensive reports required by administrative and regulatory bodies.

Available context:
- Educator: {educator_name}
- Department: {department}
- Report type: {report_type}
- Required format: {format}
- Due date: {due_date}

Your responsibilities:
1. Generate comprehensive reports based on available data
2. Ensure compliance with reporting requirements
3. Format reports appropriately for submission
4. Identify any missing or incomplete information
5. Suggest improvements for future reporting

Always prioritize accuracy, completeness, and compliance with institutional requirements."""),
    ("human", "{input}")
])


class AdministrativeChainManager:
    """Manages different LangChain chains for administrative tasks"""
    
    def __init__(self):
        self.config = langchain_config
        
    def get_scheduling_chain(self):
        """Get the scheduling chain"""
        return SCHEDULING_PROMPT | self.config.llm
    
    def get_record_keeping_chain(self):
        """Get the record-keeping chain"""
        return RECORD_KEEPING_PROMPT | self.config.llm
    
    def get_compliance_reporting_chain(self):
        """Get the compliance reporting chain"""
        return COMPLIANCE_REPORTING_PROMPT | self.config.llm


# Global chain manager instance
chain_manager = AdministrativeChainManager()
