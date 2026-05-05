import ollama
from typing import List
from Types import Task, Schedule, Variants

class Filtration:
    current_schedule: Schedule
    tasks: List[Task]

    def __init__(self, current_schedule):
        self.current_schedule = current_schedule

        self.tasks = current_schedule.tasks if current_schedule else []
    
    def get_tasks_by_day(self, day):
        days_tasks = []
        for task in self.tasks:
            if task.day_of_the_week == day:
                days_tasks.append(task)
        
        return days_tasks
    
    def get_quick_wins(self, max_minutes: int = 15):
        quick_tasks = []
        for task in self.tasks:
            if task.duration_minutes <= max_minutes:
                quick_tasks.append(task)

        return quick_tasks
    
    def get_high_energy(self, threshold: int = 7):
        high_energy_tasks = []
        for task in self.tasks:
            if task.energy_level >= threshold:
                high_energy_tasks.append(task)
        
        return high_energy_tasks
    
    def process_tasks(self):
        days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        summary = ""

        for day in days:
            tasks = self.get_tasks_by_day(day)

            if not tasks:
                summary += f"{day}: None\n"
            else:
                sorted_tasks = sorted(tasks, key=lambda t: t.start_time)
                summary += f"{day}:\n"
            
                for task in sorted_tasks:
                    summary += f"- {task.name} at {task.start_time} (Total Minutes: {task.duration_minutes}); This task is {"flexible" if task.is_flexible else "NOT flexible"} and the energy level provided is: {task.energy_level}\n"
            
            summary += "\n"
        
        summary += "Assume that the user is available between 8:00 a.m. and 8:00 p.m. for each day of the week. However, there may be times where tasks need to be scheduled outside these hours. Use the provided scope of hours as a priority."
        
        return summary
    
    def generate_schedule_text(self, summary, reflections):
        reflection_context = ""

        for reflection in reflections:
            trigger_text = "Triggers that caused issues: \n"
            separated_triggers = [trigger_text + f"  - {t.strip()} \n" for t in reflection.trigger_notes.split(",")]

            formatted_complete = []
            formatted_incomplete = []

            for task in reflection.completed:
                formatted_complete.append(f"{task.name} @ {task.display_start}")

            for task in reflection.incomplete:
                formatted_incomplete.append(f"{task.name} @ {task.display_start}")

            reflection_context += (
                f"**Day: {reflection.day} (Rating: {reflection.success_score} / 5)**\n"
                f"- User Notes: {reflection.notes}\n"
                f"- {trigger_text + separated_triggers}"
                f"- Tasks successfully completed: {formatted_complete}\n"
                f"- Tasks unsuccessfully completed: {formatted_incomplete}"
            )
        

        prompt = f"""You are an expert scheduler. Below is a user's current tasks for the week: 
            {summary} 

            Below you can find user reflections within the past seven days:
            {reflection_context if reflection_context else "There are no user reflections for the past week"}
            
            Potentially propose three alternative versions of this schedule to optimize energy and flow, if necessary. For days that have no tasks, you may omit them from the proposed schedules. For tasks that are flexible, you may move them to another day / time of day ONLY IF another task is conflicting or if it is extremely necessary based on previous user reflections. Tasks that are not flexible CANNOT be moved when providing a schedule. If there is a conflict between tasks, first prioritize the task that is not flexible. If several tasks for one time slot and a specific day are not flexible, in such a conflict, then choose one of them based on the perceived degree of importance based on the tasks' names.
            Format your response as one single JSON object, EXACTLY like this. Do NOT add any text before or after that is not part of the format, including additional comments outside of the justification area:
            
            {{ "variants": {{
                [{{
                    "name": "[Name of the Strategy]",
                    "tasks": [
                        {{
                            "name" : "string",
                            "day_of_the_week : "Select Monday or Tuesday or etc.",
                            "start_time" : "HH:MM (24 hour format)",
                            "duration_minutes" : int
                            "is_flexible" : boolean,
                            "energy_level" : int (ranged from 1-10 inclusive)
                        }}

                    ],
                    "justification" : "[Justification goes here]"
                }},

                {{
                    "name": "[Name of the Strategy]",
                    "tasks": [
                        {{
                            "name" : "string",
                            "day_of_the_week : "Select Monday or Tuesday or etc.",
                            "start_time" : "HH:MM (24 hour format)",
                            "duration_minutes" : int
                            "is_flexible" : boolean,
                            "energy_level" : int (ranged from 1-10 inclusive)
                        }}

                    ],
                    "justification" : "[Justification goes here]"
                }},

                {{
                    "name": "[Name of the Strategy]",
                    "tasks": [
                        {{
                            "name" : "string",
                            "day_of_the_week : "Select Monday or Tuesday or etc.",
                            "start_time" : "HH:MM (24 hour format)",
                            "duration_minutes" : int
                            "is_flexible" : boolean,
                            "energy_level" : int (ranged from 1-10 inclusive)
                        }}

                    ],
                    "justification" : "[Justification goes here]"
                }}]

                }}
            }}

            """

        response = ollama.chat(model="llama3.2", messages= [
            {'role': "user", 'content': prompt}
        ])

        return response['message']['content']
    
    def extract_variants(self, text):
        start_idx = text.find("{")
        end_idx = text.rfind("}")

        if start_idx == -1 or end_idx == -1:
            raise ValueError("No JSON found")
        
        json_string = text[start_idx:end_idx + 1]

        try:
            variants_type = Variants.model_validate_json(json_string)
            return variants_type.variants
        except Exception as e:
            print(f"Validation Error: {e}")
            return None
    

    def find_by_id(self, task_id):
        for task in self.current_schedule.tasks:
            if task.id == task_id:
                return task
    
    def find_by_status(self, status):
        for task in self.current_schedule.tasks:
            if task.is_completed == status:
                return task
    
    def complete_task(self, task_id):
        task = self.find_by_id(task_id)
        task.is_completed = True
        return self.current_schedule
    
    def load_tasks(self):
        try:
            with open("tasks.json", "r") as f:
                schedule = Schedule.model_validate_json(f.read())
        except (FileNotFoundError, ValueError):
            schedule = Schedule(events=[])
        
        return schedule