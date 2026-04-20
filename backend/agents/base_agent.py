"""
MahaKrushi AI — Base Agent
All AI agents inherit from this class.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert
import json


class BaseAgent(ABC):
    """Abstract base for all MahaKrushi agents."""

    name: str = "BaseAgent"

    @abstractmethod
    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        """Execute the agent and return structured output."""
        pass

    def get_explanation(self, output: dict, lang: str = "en") -> str:
        """Return human-readable explanation of agent output."""
        return output.get(f"explanation_{lang}", output.get("explanation_en", ""))

    async def log_action(
        self,
        db: AsyncSession,
        farmer_id: int,
        action_type: str,
        input_summary: str,
        output_summary: str,
        confidence_pct: int = 75,
    ):
        """Write an AgentAction audit record."""
        try:
            from models.agri_intelligence import AgentAction
            action = AgentAction(
                agent_name=self.name,
                farmer_id=farmer_id,
                action_type=action_type,
                input_summary=input_summary,
                output_summary=output_summary,
                confidence_pct=confidence_pct,
                executed_at=datetime.utcnow(),
            )
            db.add(action)
            await db.commit()
        except Exception as e:
            print(f"[{self.name}] action log error: {e}")
