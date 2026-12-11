"""
News Analyst (`news_analyst`), deterministic v1: reports scheduled high-impact events near a timestamp.

It only knows the events it is given. With no calendar supplied it says so; it never invents sentiment (S-06).
"""
from datetime import datetime, timedelta
from typing import List

from pydantic import BaseModel

from app.agents.base_agent import BaseAgent

IMMINENT = timedelta(minutes=30)


class ScheduledEvent(BaseModel):
    name: str
    time: datetime
    impact: str                          # LOW | MEDIUM | HIGH


class NewsAnalystInput(BaseModel):
    timestamp: datetime
    events: List[ScheduledEvent] = []


class NewsAnalystOutput(BaseModel):
    has_calendar: bool
    high_impact_event_imminent: bool
    upcoming: List[str]
    explanation: str


class NewsAnalystAgent(BaseAgent[NewsAnalystInput, NewsAnalystOutput]):
    agent_id = "news_analyst"
    agent_name = "News Analyst"

    async def execute(self, input_data: NewsAnalystInput) -> NewsAnalystOutput:
        now = input_data.timestamp
        soon = [e for e in input_data.events if timedelta(0) <= e.time - now <= timedelta(hours=24)]
        imminent = any(e.impact == "HIGH" and e.time - now <= IMMINENT for e in soon)
        if not input_data.events:
            text = "No event calendar connected; news is not considered."
        elif soon:
            text = f"{len(soon)} scheduled event(s) in the next 24 hours."
        else:
            text = "No scheduled events in the next 24 hours."
        return NewsAnalystOutput(has_calendar=bool(input_data.events), high_impact_event_imminent=imminent,
                                 upcoming=[e.name for e in soon], explanation=text)
