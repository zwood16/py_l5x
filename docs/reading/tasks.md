# Tasks

Tasks are executors that schedule programs to run at specified intervals or on specific events. Each task collection holds a collection of programs it is responsible for scheduling and executing. These are the same as the program objects found in `Project.programs`, just organized by their parent task.

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    ```

```python
for task_name, task in project.tasks.items():
    print(task_name, task.type_)
```

```bash
EventTask EVENT
MainTask CONTINUOUS
PeriodicTask PERIODIC
SafetyTask PERIODIC
```

A task has its type, priority, rate and watchdog settings, and the names of the programs it schedules:

```python
task = project.tasks["MainTask"]
print(task.type_)
print(task.priority)
print(task.rate)  # CONTINUOUS tasks have no fixed rate
print(task.watchdog)

print("Programs:")

for prog_name in task.scheduled_program_names:
    print(prog_name)
```

```bash
CONTINUOUS
10
None
500
Programs:
MainProgram
AnotherProgram
Robot
SFC_GearChange
Add_Cream_M2
Add_Egg_M2
Add_Milk_M2
Add_Sugar_M2
Agitate_M2
Heat_M2
Recipe_Ops
```
