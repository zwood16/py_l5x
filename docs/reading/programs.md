# Programs, Routines, and Rungs

Programs are the main organizational units for logic in the controller. Each program contains local tags and one or more routines. Routines are where the actual logic lives — either in **ladder logic** format (RLL, relay ladder logic), **structured text** (ST), **function block diagrams** (FBD), or **sequential function charts** (SFC).

??? example "Example setup"

    The examples on this page use the example project from the repository's test
    fixtures ([`tests/fixtures/example.L5X`](https://github.com/zwood16/py_l5x/tree/main/tests/fixtures)):

    ```python
    from py_l5x import load

    project = load("example.L5X")
    main_program = project.programs["MainProgram"]
    ```

Program can be found under `project.programs` or under their respective tasks:

```python
print(project.programs)
print(project.tasks["MainTask"].programs)
```

```bash
ProgramsCollection([
    'AnotherProgram',
    'EventProgram',
    'MainProgram',
    'PeriodicProgram',
    'Robot',
    'SafetyProgram',
    'Unscheduled'
])
_ScheduledPrograms(['MainProgram', 'AnotherProgram', 'Robot'])
```

Every program names it's main routine (the entry point) with the `main_routine_name` property:

```python
for prog_name, prog in project.programs.items():
    print(prog_name, "-", prog.main_routine_name)
```

```bash
AnotherProgram - Main
EventProgram - Main
MainProgram - MainRoutine
PeriodicProgram - main
Robot - Main
SafetyProgram - Main
Unscheduled - Main
```

Programs hold their routines in a collection, and have a few flags:

```python
print(main_program.disabled)
print(main_program.test_edits)

for rtn_name, rtn in main_program.routines.items():
    print(f"{rtn_name} ({rtn.type_})")
```

```bash
False
False
MainRoutine (RLL)
SequenceRoutine (RLL)
```

## Ladder logic

RLL routines have a list of `rungs`. Each rung has a `number`, its neutral `text` (the ladder logic), and an optional `comment`:

```python
rtn = main_program.routines["SequenceRoutine"]

rung = rtn.rungs[2]
print(f"Rung {rung.number}: {rung.text}")
print(rung.comment)
```

```bash
Rung 2: SeqCtrl(sequence,1,0);
/////////   Sequence Status and Control   /////////

<
Note: the "mode" should typically be connected to the system mode (1/True for Auto)
...
>
```

## Structured text

ST routines have `st_code` (the full body as a string) and `st_lines`:

```python
st_rtn = project.programs["AnotherProgram"].routines["StructuredTextRoutine"]

# print the first 15 lines
for line in st_rtn.st_lines[:15]:
    print(line.number, line.text)
```

```bash
0 (*
1 Example of a structured text program. Loops through an inc a number
2
3 This is a multiline comment
4 	- Some indented text
5
6 *)
7
8 // loop here
9 j := 0;
10 for i:=0 to 31 by 1 do
11  	if i mod 2 = 1 then
12		    j := j+1;
13	    end_if;
14 end_for;
```

## Logic and comments

Both routine types expose `logic` (RLL: each rung's neutral text; ST: code with comments stripped) and `comments` (RLL: rung comments; ST: `//` and `(* ... *)` comments):

```python
print(rtn.logic[:3])
print(st_rtn.logic[:2])
print(len(rtn.comments))
```

```bash
['NOP();', 'NOP();', 'SeqCtrl(sequence,1,0);']
['j := 0;', 'for i:=0 to 31 by 1 do']
10
```

`Routine.as_text()` / `print_text()` and `Program.logic_text()` / `print_logic_text()` render ladder rungs as a header, an optional `Comment` block with the full (possibly multi-line) comment, and a `Logic` block. Rungs are separated by a blank line, and the `Comment` block is omitted when a rung has no comment. `print_text()` and `print_logic_text()` print the result, and `print_logic_text()` also returns the text:

```python
project.programs["AnotherProgram"].routines["io"].print_text()
```

```bash
Rung 0 ---------------------------------
Logic
GenericInput(TestInput,Local:1:I.Pt00.Data);

Rung 1 ---------------------------------
Comment
Example of writing a message to another PLC
Logic
MSG(message_tag);
```

## FBD and SFC Coming Soon
