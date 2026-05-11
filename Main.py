import streamlit as st
from datetime import datetime
from Types import Task, Schedule, Entry, Reflection
from Filtration import Filtration

st.set_page_config(layout="wide")

class SchedulerMain:
    def __init__(self):
        self.schedule = self.load_tasks()
        self.journal = self.load_journal()
        self.variants = None
        self.filtration = Filtration(current_schedule=self.schedule)

    def load_tasks(self):
        try:
            with open("tasks.json", "r") as f:
                schedule = Schedule.model_validate_json(f.read())
        except (FileNotFoundError, ValueError):
            schedule = Schedule(tasks=[])
        
        return schedule

    def load_journal(self):
        try:
            with open("journal.json", "r") as f:
                journal = Reflection.model_validate_json(f.read())
        except (FileNotFoundError, ValueError):
            journal = Reflection(reflections=[])
        
        return journal
    
    def get_tasks_by_day(self, day):
        days_tasks = []
        for task in self.schedule.tasks:
            if task.day_of_the_week == day:
                days_tasks.append(task)

        return days_tasks
    
    def add_new_task(self, title, day, start, length, flexibility, energy):
        new_task = Task(name=title, day_of_the_week=day, start_time=start, duration_minutes=length, is_flexible=flexibility, energy_level=energy)
        self.schedule.tasks.append(new_task)
        self.save_all()
        pass

    def update_task(self, task_id, new_name="", new_day="", new_start="", new_length=0, new_flex=False, new_energy=0):
        for task in self.schedule.tasks:
            if task.id == task_id:
                if new_name:
                    task.name = new_name

                if new_day:
                    task.day_of_the_week = new_day
                
                if new_start:
                    task.start_time = new_start
                
                if new_length != task.duration_minutes and new_length > 0:
                    task.duration_minutes = new_length
                
                if new_flex != task.is_flexible:
                    task.is_flexible = new_flex
                
                if new_energy != task.energy_level:
                    task.energy_level = new_energy

                break
        
        self.save_all()

    def delete_task(self, task_id):
        updated_tasks = []
        for task in self.schedule.tasks:
            if task.id == task_id:
                continue

            updated_tasks.append(task)
        
        self.schedule.tasks = updated_tasks

        self.save_all()

    def process_time_output(digits, period):
        try:
            string = f"{digits.strip()} {period}"
            time = datetime.strptime(string, "%I:%M %p")
            return time.strftime("%H:%M")
        except ValueError:
            try:
                time = datetime.strptime(f"{digits.strip()} {period}", "%I %p")
                return time.strftime("%H:%M")
            except:
                return "00:00"
    
    def generate_calendar_grid(self, tasks, prefix="orig"):
        st.markdown("""
        <style>
            .calendar-col [data-testid="stVerticalBlock"] { gap: 0rem !important; }
        </style>
        """, unsafe_allow_html=True)

        c1, c2 = st.columns([6, 1])
        with c2:
            if st.button("Clear All", key=f"ca_{prefix}", help="Delete entire weekly schedule", use_container_width=True):
                self.schedule = Schedule(tasks=[])
                self.save_all()
                st.rerun()

        cols = st.columns([0.9, 1, 1, 1, 1, 1, 1, 1])

        with cols[0]:
            for h in range(0, 24):
                with st.container(height=ROW_HEIGHT, border=False):
                    hour = datetime.strptime(f"{h:02d}:00", "%H:%M").strftime("%I:%M %p")
                    st.write(f"***{hour}***")

        for i, day in enumerate(days):
            with cols[i+1]:
                days_tasks = [t for t in tasks if t.day_of_the_week == day]
                st.markdown('<div class="calendar-col">', unsafe_allow_html=True)

                for hour in range(0, 24):
                    current_h_start = hour * 60
                    current_h_end = (hour + 1) * 60
                    
                    with st.container(height=ROW_HEIGHT, border=False):
                        slotted_tasks = []
        
                        for task in days_tasks:
                            t_h, t_m = map(int, task.start_time.split(":"))
                            t_start = (t_h * 60) + t_m
                            t_end = t_start + task.duration_minutes

                            if t_start < current_h_end and t_end > current_h_start:
                                slotted_tasks.append(task)

                        if slotted_tasks:
                            slotted_tasks.sort(key=lambda x: x.start_time)
                            last_end_min = 0
                            
                            for slot_task in slotted_tasks:
                                t_h, t_m = map(int, slot_task.start_time.split(":"))
                                
                                t_start = (t_h * 60) + t_m
                                t_end = t_start + slot_task.duration_minutes

                                visible_start = max(current_h_start, t_start)
                                visible_end = min(current_h_end, t_end) 
                                display_mins = visible_end - visible_start

                                start_min = visible_start - current_h_start

                                gap_mins = start_min - last_end_min
                                spacer_h = int((gap_mins / 60) * ROW_HEIGHT)

                                if spacer_h > 0:
                                    st.markdown(f'<div style="height:{spacer_h}px;"></div>', unsafe_allow_html=True)
                                
                                task_h = max(25, int((display_mins / 60) * ROW_HEIGHT))

                                is_first_hour = t_start >= current_h_start

                                if is_first_hour:
                                    st.markdown(f"""
                                    <div style="height:{task_h}px; border-left: 5px solid #2e7d32; 
                                                background-color: rgba(46, 125, 50, 0.1); border-radius: 4px; 
                                                margin-bottom: 2px; overflow: hidden;">
                                    """, unsafe_allow_html=True)

                                    with st.popover(f"{slot_task.name}", use_container_width=True):
                                        self.generate_task_popover(slot_task, prefix)
                                else:
                                    st.markdown(f'<div style="height:{task_h}px; border-left: 5px solid #2e7d32; background-color: rgba(46, 125, 50, 0.1); border-radius: 4px;"></div>', unsafe_allow_html=True)

                                st.markdown("</div>", unsafe_allow_html=True)
                                
                                last_end_min = start_min + display_mins

                        else:
                            st.write("")
                         
                st.markdown("</div>", unsafe_allow_html=True)

    def generate_task_popover(self, task, prefix):
        st.write(f"{task.name}")

        new_name = st.text_input("Name", value=task.name, key=f"n_{prefix}_{task.id}")

        new_day = st.selectbox("Day", options=days, index=days.index(task.day_of_the_week), key=f"dw_{prefix}_{task.id}")

        c1, c2 = st.columns([0.7, 0.3])
        with c1:
            digits = datetime.strptime(task.start_time, "%H:%M").strftime("%I:%M")
            new_digits = st.text_input("Time", value=digits, key=f"dig_{prefix}_{task.id}")
        with c2:
            ampm = datetime.strptime(task.start_time, "%H:%M").strftime("%p")

            if ampm == "AM":
                p_idx = 0
            else:
                p_idx = 1

            new_ampm = st.radio(" ", ["AM", "PM"], index=p_idx, horizontal=True, key=f"ampm_{prefix}_{task.id}")

        new_start_time = SchedulerMain.process_time_output(new_digits, new_ampm)
        new_duration_min = st.number_input("Duration (mins)", value=task.duration_minutes, step=5, key=f"d_{prefix}_{task.id}")

        label_col, flex_col = st.columns([0.5, 0.5])

        if task.is_flexible == "Yes":
            f_idx = 0
        else:
            f_idx = 1

        with label_col:
            st.info("Is the task flexible?")
        with flex_col:
            new_flex = st.radio(" ", ["Yes", "No"], index=f_idx, key=f"f_{prefix}_{task.id}", horizontal=True)

        if new_flex == "Yes":
            new_flex = True
        else:
            new_flex = False

        new_energy = st.select_slider(
            "Anticipated Energy Level",
            options=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            value=task.energy_level,
            help="1 = Extremely Easy  |  10 = Requires Deep Focus",
            key = f"en_{prefix}_{task.id}"
        )

        col_save, col_del = st.columns(2)
        with col_save:
            if st.button("Update", key=f"save_{prefix}_{task.id}", type="primary"):
                app.update_task(task.id, new_name, new_day, new_start_time, new_duration_min, new_flex, new_energy)
                st.rerun()
        with col_del:
            if st.button("✅", key=f"del_{prefix}_{task.id}"):
                app.delete_task(task.id)
                st.rerun()

    def generate_reflection_bar(self):
        days_tasks = self.get_tasks_by_day(datetime.now().strftime("%A"))

        finished = st.multiselect(
            "What was completed?", 
            options = days_tasks,
            format_func=lambda t: f"{t.name} ({t.display_start})",
            key="completed_tasks_selector"
            )

        unfinished = [t for t in days_tasks if t not in finished]

        rating = st.slider("Success Rating", 1, 5, 3)

        reflection_notes = st.text_area(
                "What did you accomplish today?",
                placeholder = "e.g. Finished the design aspect, but struggled with implementation...",
                height = 150,
                help = ""
            )
        
        triggers = st.text_area(
            "List any triggers that led you to be unproductive",
            placeholder = "e.g. Social media, loud noise, overwhelmed, bored",
            height = 80
        )

        if st.button("Submit"):
            reflection = Entry(
                day=datetime.now().strftime("%A"),
                completed=finished,
                incomplete=unfinished,
                success_score=rating,
                notes=reflection_notes,
                trigger_notes=triggers
            )

            if len(self.journal.reflections) >= 7:
                self.journal.reflections.append(reflection)
                self.journal.reflections = self.journal.reflections[-7:]
            else:
                self.journal.reflections.append(reflection)

            self.save_all()

    def generate_weekly_reflection_view(self):
        st.subheader("Weekly Insights")
        weekly_reflections = self.load_journal()

        if not weekly_reflections.reflections:
            st.info("Reflection history is currently empty")
            return
        
        for ref in reversed(weekly_reflections.reflections):
            with st.container(border=True):
                col1, col2 = st.columns([1, 4])

                with col1:
                    success_score = ref.success_score
                    st.markdown(f"### Rating: {success_score} / 5")
                    st.caption(f"Day: {ref.day}")

                    if st.button("🗑️", key=f"del_{ref.id}", help="Delete Entry"):
                        self.journal.reflections = [entry for entry in self.journal.reflections if entry.id != ref.id]
                        self.save_all()
                        st.rerun()

                with col2:
                    st.markdown(f"**Daily Notes:** {ref.notes}")

                    formatted_complete = []
                    formatted_incomplete = []

                    for task in ref.completed:
                        formatted_complete.append(f"{task.name} @ {task.display_start}")

                    for task in ref.incomplete:
                        formatted_incomplete.append(f"{task.name} @ {task.display_start}")

                    st.caption(f"Completed Tasks: {formatted_complete}")
                    st.caption(f"Incomplete Tasks: {formatted_incomplete}")

                    if ref.trigger_notes:
                        separated_triggers = [t.strip() for t in ref.trigger_notes.split(",")]
                        st.markdown("Avoid these triggers:")

                        trigger_html = " ".join([f'<span style="background-color: #ff4b4b33; color: #ff4b4b; padding: 2px 8px; border-radius: 10px; font-size: 0.8rem; margin-right: 5px;">{t}</span>' for t in separated_triggers])
                        st.markdown(trigger_html, unsafe_allow_html=True)

        st.divider()
        if st.button("Clear Reflection History", type="secondary"):
            self.journal.reflections = []
            self.save_all()
            st.rerun()

    def generate_comparison_view(self, variations=None):
        if variations:
            if 'variant_index' not in st.session_state:
                st.session_state.variant_index = 0

            if st.session_state.variant_index >= len(variations):
                st.session_state.variant_index = 0

            current_variant = variations[st.session_state.variant_index]

            st.markdown(f'### Strategy: {current_variant.name}')
            st.caption(f'Justification: {current_variant.justification}')
            
            st.markdown(f"<h5 style='text-align: center';>Smart({st.session_state.variant_index + 1}/{len(variations)})", unsafe_allow_html=True)
            self.generate_calendar_grid(current_variant.tasks, prefix=f"v_{st.session_state.variant_index}")

            st.divider()
            nav1_col, nav2_col, nav3_col, nav4_col = st.columns([1, 1, 2, 2])

            with nav1_col:
                if st.button("⏪ Prev", use_container_width=True):
                    st.session_state.variant_index = (st.session_state.variant_index - 1) % len(variations)
                    st.rerun()

            with nav2_col:
                if st.button("⏭️ Next", use_container_width=True):
                    st.session_state.variant_index = (st.session_state.variant_index + 1) % len(variations)
                    st.rerun()
            
            with nav3_col:
                if st.button("✅ Apply Schedule", use_container_width=True, type="primary"):
                    self.schedule = Schedule(tasks=current_variant.tasks)
                    self.save_all()
                    st.success("Successfully Updated!")
                    st.rerun()
            
            with nav4_col:
                if st.button("❌ Exit Comparison", use_container_width=True):
                    app.variants = None
                    st.rerun()

        else:
            st.info("Run the Optimizer to see the Smart Schedule!")


    def save_all(self):
        json_tasks = self.schedule.model_dump_json(indent=2)
        json_journal = self.journal.model_dump_json(indent=2)

        with open("tasks.json", "w") as f:
            f.write(json_tasks)

        with open("journal.json", "w") as f:
            f.write(json_journal)

        pass


if "app" not in st.session_state:
    try:
        st.session_state["app"] = SchedulerMain()
        print(f"Sucessfully initialized app: {st.session_state}")
    except Exception as e:
        print(f"Unable to initialize: {e}")

if "app" in st.session_state:
    app = st.session_state["app"]

days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
st.title("ChronoLens")

# Task Submissions
with st.form("task_form"):
    title = st.text_input("Task Name")
    day = st.selectbox("Day", ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])

    time_col, ampm_col = st.columns([0.7, 0.3])
    with time_col:
        time = st.text_input("Start Time")

    with ampm_col:
        ampm = st.radio(" ", ["AM", "PM"], horizontal=True)

    start = SchedulerMain.process_time_output(time, ampm)

    length = st.number_input("Duration (mins)", min_value=10, step=5)

    label_col, flex_col = st.columns([0.5, 0.5])

    with label_col:
        st.info("Is the task flexible?")
    with flex_col:
        is_flexible = st.radio(" ", ["Yes", "No"], horizontal=True)

    if is_flexible == "Yes":
        is_flexible = True
    else:
        is_flexible = False

    energy = st.select_slider(
        "Anticipated Energy Level",
        options=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        value=1,
        help="1 = Extremely Easy  |  10 = Requires Deep Focus"
    )

    submit = st.form_submit_button(label="Add Task")

    if submit:
        app.add_new_task(title, day, start, length, is_flexible, energy) # Displays & stores time using am/pm
        st.success(f"Added {title}!")
        st.rerun()

# Build the UI
with st.expander("Reflection 📝"):
    app.generate_reflection_bar()
    app.generate_weekly_reflection_view()

st.divider()

st.subheader("Weekly Overview")

ROW_HEIGHT = 100
cols = st.columns([1, 1, 1, 1, 1, 1, 1, 1])

for i, col in enumerate(cols):
    if i == 0:
        col.write("Time")
    else:
        day_name = days[i-1]

        with col:
            h_text, h_button = st.columns([1, 3])

            with h_text:
                st.write(f"***{day_name[:3]}***")

            with h_button:
                if st.button("x", key=f"clear_header_{day_name}", help=f"Clear {day_name}"):
                    app.schedule = Schedule(tasks=[t for t in app.schedule.tasks if t.day_of_the_week != day_name])
                    app.save_all()
                    st.rerun()

with st.expander(""):
    if not app.variants:
        with st.container(height=500):
            app.generate_calendar_grid(app.schedule.tasks)
    else:
        with st.container(height=200):
            app.generate_calendar_grid(app.schedule.tasks)

st.divider()
st.subheader("Optimized Schedule")

second_cols = st.columns([1, 1, 1, 1, 1, 1, 1, 1])
for i, col in enumerate(second_cols):
    if i == 0:
        col.write("Time")
    else:
        col.write(f"***{days[i-1][:3]}***")

with st.expander(""):
    with st.container(height=200):
        app.generate_comparison_view(app.variants)
    
    with st.form("generation_form"):
        if st.form_submit_button(label = "Generate Schedules"):
            summary = app.filtration.process_tasks()
            optimized_schedule_text = app.filtration.generate_schedule_text(summary, app.journal.reflections)
            app.variants = app.filtration.extract_variants(optimized_schedule_text)
            st.rerun()

