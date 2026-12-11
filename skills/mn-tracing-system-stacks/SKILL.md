---
name: mn-tracing-system-stacks
disable-model-invocation: true
description: >
  Trace a live system stack end to end (device, bus, driver, kernel subsystem,
  daemon, library, app) with one running unit, measured on the user's machine,
  and draw it as a diagram page: topology, names, discovery chain, process and
  thread map, sequence diagrams, call stacks. Triggers: the user asks how data
  gets from hardware to their code, "explain the chain", "who calls whom",
  "what is this /dev or /sys thing", "how does layer A know to find layer B",
  or asks for a call graph or sequence diagram of a running system. For a
  repo's own code, use mn-code-map. For a paper or method, use
  mn-paper-rewrite.
compatibility: claude-code
metadata:
  tags: "Systems, Linux, Drivers, Diagrams, Explanation"
  category: "writing"
---

# mn-tracing-system-stacks

I understand a system stack by following one **running unit** through it: one
packet, one buffer, one request. At each hop I want the object, its name as the
system prints it, who calls whom, and how the data crosses the boundary.
I read diagrams faster than prose. A long prose document about a stack is hard
for me to read, so the page leads with figures.

## Rules

- **Measured beats recalled.** Every fact comes from the live machine or from
  source code, and carries an **evidence grade**:
  - `traced`: seen at runtime (a gdb backtrace, a live `/proc` read).
  - `symbol`: the name exists in the running binary or kernel; order taken from source.
  - `source`: from upstream source or docs only.
  - `unchecked`: say so in the text.
- **Exact names.** Write IDs as the system prints them: `0a:00.0`, `1-2:1.0`,
  `usb1`, major/minor numbers, thread names, file paths.
- **No black boxes.** "The driver hands it to the kernel" is not a hop. Each
  hop names the function that runs, the object or buffer it acts on, and the
  thread or context (process, kernel thread, interrupt) that runs it, or
  says `unchecked`.
- **Hands off.** Read state; never stop, restart or reconfigure a process or
  service the user started. Before freeing a port or killing a pid, confirm
  you started it.

## Steps

1. **Pin the running unit.** Write one sentence: "one <unit> from <source> to
   <sink>". Done when the sentence names a concrete unit and both ends.

2. **Inventory each layer on the live machine.** Use the commands in
   [references/evidence.md](references/evidence.md). For each layer, record the
   object, its printed ID, and the command that showed it. Done when every
   layer between source and sink has at least one object with an ID and a grade.

3. **Catch the call stacks.** Start the user's program under gdb (attaching
   fails when `ptrace_scope=1`) and break at each hand-off function. Read
   kernel and daemon function names from symbols. Done when each thread on the
   path has a stack, or a line saying why it has none.

4. **Answer the user's own questions first.** "What is this file", "how many
   devices", "how does A find B", "who calls whom". Each one maps to a figure
   below. Done when every question the user asked has a figure or table that
   answers it.

5. **Draw the figure set.** Draw each figure whose question applies; skip the rest.

   | Figure | Answers | Shape |
   |---|---|---|
   | Topology | Where is the device physically? | Bus tree, CPU to device. PCI addresses, USB bus and port. Labeled arrows for MMIO, interrupts (MSI-X), DMA. |
   | One object, many names | What is this file or ID? | Left-to-right ladder from the hardware ID to the handle the app opens. Brackets mark hardware, kernel, daemon, and virtual names. Each name says what it is: a hardware ID, a kernel object, a file descriptor, a pointer in the process, a daemon handle. |
   | Inventory table | How many devices are there? | Every sibling object of the same kind, and which one is on the path. |
   | Discovery chain | How does layer A find layer B? | Top-to-bottom steps. The **match key** on each arrow: PCI class or vendor:device ID, USB interface class, modalias, uevent subsystem, the daemon's monitor filter. |
   | Process and thread map | Who talks to whom? | One band per process and one for the kernel. Threads inside, with scheduling policy. The hand-off on each crossing: mmap, shared memory, eventfd, socket, queue. |
   | Setup sequence | What happens on plug-in, open and close? | Lifelines from device to app. Dividers between "device appears", "app opens it" and "app closes it". The close part shows who frees each buffer and handle. |
   | Steady-state sequence | What happens per running unit? | Lifelines again. Each clock is a frame: "every 1 ms", "per buffer", "when a transfer completes". |
   | Call stacks | Which function calls which? | One column per thread, caller on top, the caught frame highlighted, a grade badge per column. |
   | Sizes and formats | What shape is the data at each hop? | Table: hop, unit, count, time, bytes, format, and how it crosses (pointer, copy, DMA, shared mapping). Mark where memory is allocated or copied. A hex dump of one unit when the format matters. |

   One color per layer, used the same way in every figure. One accent color for
   the data path. Label every arrow with a verb or a mechanism.

6. **Build the page.** Load `mn-organizing-project-docs` and `artifact-design`.
   Write a generator script next to the page that imports
   [scripts/svg_kit.py](scripts/svg_kit.py) (copy it into the project), so
   coordinates live in code and the page can be rebuilt. Each section has at
   most three sentences of prose, then the figure, then a caption that states
   the figure's claim. Done when the generator runs and every SVG parses as XML.

7. **Look once, fix, publish.** Take one full-page screenshot (headless
   Chromium; a snap Chromium reads only files under `$HOME`, so copy the page
   there first) and fix what it shows:
   - a label hidden behind a box drawn later: draw the label after the box;
   - frame tabs on top of the first message: start rows 42 px below the frame top;
   - text crossing lines: give labels the `halo` class;
   - a box clipped at the edge: recompute widths so the last box ends inside the viewBox.

   Then publish, and answer in chat: the outcome first, short answers to the
   user's questions, then the link.

## Example: PCI and USB

`python3 scripts/svg_kit.py --demo out.html` writes a small page with a
PCI-to-USB topology and a USB enumeration sequence. Use it to check the kit
and as a model for figure style.
