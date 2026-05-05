import uuid
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timedelta

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(description="Name of the event")
    day_of_the_week: str = Field(description="A day of the week; if not specified, any day of the week")
    start_time: str = Field(description="Start time of the event")

    @property 
    def display_start(self) -> str:
        return datetime.strptime(self.start_time, "%H:%M").strftime("%I:%M %p")

    duration_minutes: int = Field(description="Duration in minutes")
    is_flexible: bool
    energy_level: int = 5

    @property
    def display_end(self) -> str:
        start = datetime.strptime(self.start_time, "%H:%M")
        end = start + timedelta(minutes=self.duration_minutes)
        return end.strftime("%I:%M %p")
    
    is_completed: bool = False

class Schedule(BaseModel):
    tasks: List[Task]

class Variant(BaseModel):
    name: str
    tasks: List[Task]
    justification: str

class Variants(BaseModel):
    variants: List[Variant]

class Entry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    day: str
    completed: List[Task]
    incomplete: List[Task]
    success_score : int
    notes: Optional[str] = ""
    trigger_notes: Optional[str] = ""

class Reflection(BaseModel):
    reflections: List[Entry] = []