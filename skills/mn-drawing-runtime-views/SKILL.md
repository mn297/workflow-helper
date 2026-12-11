---
name: mn-drawing-runtime-views
disable-model-invocation: true
description: >
  Draw the runtime view of a robotics or streaming system, planned or running:
  which processes and threads exist, what flows between them at what rate,
  what each component takes in and gives back (an interface contract table),
  which clock stamps what, how long each hop takes, and where the loops close.
  Use it whenever the user asks for a "bird's-eye view", "how does the whole
  loop work", "what do we send it and what comes back", "per time step or per
  frame", "at what rate", "which thread does what", "how does it get rendered",
  "what does it publish back", or plans to wire a new node, library, SLAM or
  estimator, controller, viewer or relay into a ROS or DDS system, even if
  they do not say "architecture" or "diagram". Also for: process view,
  runtime view, computation graph, ICD, cause-effect chain. For a
  hardware-to-app stack measured on the machine (driver, kernel, /dev), use
  mn-tracing-system-stacks. For a map of a repo's code, use mn-code-map. For a
  paper's method, use mn-paper-rewrite.
compatibility: claude-code
metadata:
  tags: "Robotics, ROS, Architecture, Dataflow, Timing, Diagrams"
  category: "writing"
---

# mn-drawing-runtime-views

I understand a system when I can see it running: every component, and for each
one what it receives, from whom, and what it sends, to whom. For each piece of
data I want its type, its shape and dtype, its units and frame, its rate, what
it contains, and what it means. A diagram that leaves any of that vague, or
packs it all onto the arrows, does not work for me. Prose about this does not
work either.

So the answer has three linked parts: a **component diagram** whose arrows
carry only an ID, a short name and a rate; a **data dictionary** with one row
per arrow; and **component cards** with one row per box. The IDs tie them
together: a reader finds an arrow, looks up its row, and knows everything.

The formal names, to use once so the user learns them, then plain words: the
whole is the **process view** (Kruchten's 4+1 model) or **runtime view**
(arc42, section 6). The diagram is a **dataflow diagram** (in ROS, the
**computation graph**), and structured analysis pairs it with a **data
dictionary**. The cards are **port tables**, and the dictionary plus the cards
form an **interface control document (ICD)**. A sensor-to-screen path is a
**cause-effect chain** with an **end-to-end latency** and a **data age**. The
control and observation paths form a **closed-loop block diagram**. With many
components, an **N² chart** (a matrix of senders by receivers) shows who talks
to whom at a glance.

## Rules

- **Give every box and arrow an ID, and print the legend above the diagram.**
  `E` = edge (one arrow, one data flow), `S` = source outside the processes
  you draw (a driver, a sensor, another robot process), `C` = component in the
  main process (a callback, timer, thread or worker), `L` = library called
  inside a component's thread, and one letter per further process, named in
  the legend (`V` = viewer). A reader who meets `C3` must not have to guess.
- **One arrow, one sender, one receiver, one ID** (`E1`, `E2`, ...). The
  diagram shows only `ID short-name rate`. Everything else about the data goes
  in its data dictionary row. Merged or fanned arrows hide who talks to whom.
- **Every row of the data dictionary is complete:** carrier (topic, function
  call, queue, return value, socket), crossing (a pointer within one process,
  a loaned message, or a serialized CDR copy), type, shape and dtype, size
  per message, contents (fields with units, frame and clock), rate on each
  target the user runs (robot, sim, bag), meaning (one plain sentence: what
  this tells the receiver), and grade. A value nobody knows is written
  `unchecked`, never guessed.
- **Draw a library as its own box** when the user asks what goes in and what
  comes back. Its calls and its return values become arrows with IDs, so its
  contract sits in the data dictionary like any topic.
- **Grade each fact.** `measured` (a run, a bag, a log), `read` (code or docs,
  with the file), `planned` (from a spec or this conversation), `unchecked`.
  The close lists what is `unchecked`.
- **A band is an OS process, not a node.** Several nodes can share one
  process (a component container), and nodes in one process may talk
  intra-process. Say which, because it decides whether a message is copied
  or serialized at all.
- **Keep the threads apart.** The middleware receive thread that takes a
  sample off the wire is not the executor thread that runs the callback. Draw
  them as separate boxes when the hand-off matters: queue depth, latency, a
  callback that blocks.
- **Name the integration shape** of each new part, because it decides what
  "publishes back" means: a library called in-process (returns values, puts
  nothing on the wire), a node (publishes topics and TF), a relay (copies
  topics across domains or networks), or a file (offline run, read later).
- **State the side effects.** Mark every arrow that leaves the process, and
  write "publishes nothing" on a process where it is true. A view that hides a
  writer to the robot is wrong, even if every rate is right.
- **Exact names.** Topics, frames, thread names, functions and config keys as
  the code spells them: `/rslidar_points`, `base_link`, `register_scan`.
- **Answer the user's own questions first.** Users ask in fragments ("per time
  step or per lidar frame?", "how is it rendered?"). Each fragment gets a direct
  answer that cites the arrow IDs, before the figures.
- **Zoom into one arrow on request.** When the user asks what happens inside
  one arrow (which functions run, what bytes go out), trace it with the
  "Software internals" section of `../mn-explaining-new-topics/SKILL.md`.

## Steps

1. **Pin the scope.** Write one sentence: "From <sources> to <sinks>, through
   <processes>, on <targets>." Note whether the system is running, planned, or
   both. Done when the sentence names concrete topics or devices at both ends.

2. **Inventory from code, docs and runs.** For each process: its threads and
   executor, its timers (period), its subscriptions and publishers (topic,
   type, QoS when it matters), and each library call on the path: the
   signature, and the dtype, shape, units and frame of every argument and
   return value. Read the library source for these; a docstring is often
   vaguer than the code that checks the shape. Take rates and message sizes
   from docs, bag info or a short measurement. Done when every arrow you will
   draw has a sender, a receiver and a rate, or `unchecked`.

3. **Draw the component diagram.** In chat, as an ASCII block (template
   below). One vertical band per process, with the process name and "publishes
   nothing" or "publishes: <list>" at the top. Inside a band, one box per
   component: a thread, a timer, a callback group, or a library. Under each
   box name, its thread and its trigger ("ROS thread, once per message",
   "10 Hz timer"). Sources on the left, sinks on the right. Done when each
   arrow from step 2 appears once, with its ID.

4. **Write the data dictionary.** One row per arrow, in ID order, with the
   columns below. Done when an implementer could write each call site, or each
   subscriber, from its row alone.

5. **Write the component cards.** One row per box: runs in (process and
   thread), triggered by, reads (arrow IDs), writes (arrow IDs), keeps (its
   state), cost per trigger. Done when, for each box, the user can say what it
   receives, from whom, what it sends, and to whom.

6. **Trace the cause-effect chains.** For each path from a sensor to a screen
   or an actuator: the hops by arrow ID, the latency of each, the end-to-end
   latency, and the clock that stamps the result. Name the traps: an output
   stamped with compute time instead of its input's time; a stream thinned or
   reordered before a consumer that needs every sample; an ordering
   precondition; two clocks mixed. Done when each chain has a latency or
   `unchecked`, and each trap a fix.

7. **Show the loops.** Draw the control path and the observation path side by
   side, and say where each loop closes: a controller, the robot, or the human
   watching. Say which outputs feed no loop yet. Done when the user can tell,
   for each output, whether anything acts on it.

8. **Close.** A recommendation when the user weighs options (one paragraph,
   with the cost of the rejected option), then the `unchecked` list in one or
   two lines. Offer a page in one line.

With more than about six components, add an N² chart after the diagram: rows
are senders, columns are receivers, each cell lists the arrow IDs.

### Component diagram template

Legend: `E` edge, `S` source, `C` component in process A, `L` library inside a
component's thread, `D` component in process B.

```
SOURCES            │ process A                                     │ process B
(publish on DDS)   │ (subscribes only, publishes nothing)          │
                   │                                               │
S1 sensor X ─E1─┐  │                                               │
S2 sensor Y ─E2─┼──┼─► C1 callbacks ─E3─► C2 buffer + flush ──E8───┼─► D1 store ─E9─► D2 renderer
S3 other ───E7──┘  │   thread T1,          thread T1, 10 Hz timer  │      ▲            screen rate
                   │   once per message                            │      │
                   │        E4                                     │      │
                   │        ▼                                      │      │
                   │   C3 worker ──────────E10────────────────────┼──────┘
                   │   thread T2, once per queue item              │
                   │     │ E5 call_a         ▲ E6 return           │
                   │     ▼                   │                     │
                   │   L1 library, runs inside C3's thread         │
```

### Data dictionary columns

| E | From → to | Carrier, crossing | Type, shape, dtype, size | Contents: fields, units, frame, clock | Rate (robot / sim) | Meaning | Grade |
|---|---|---|---|---|---|---|---|

### Component card columns

| Component | Runs in | Triggered by | Reads | Writes | Keeps | Cost |
|---|---|---|---|---|---|---|

## Page version (optional, when the user wants an artifact or a page)

Answer in chat first. Build a page only when the user asks for an artifact or
a page, or the view has more than about six components; otherwise offer it in
one line at the close.

To build it, hand it to a subagent, so the chat keeps going while it works:

1. Write every fact the page needs into one content file in the scratchpad:
   the legend, the boxes with their bands, the data dictionary, the component
   cards, the chains, the loops, and any concept section the user still finds
   unclear. The subagent sees only this file, so nothing can live only in the
   chat.
2. Start one subagent in the background (`model: opus`) with: the content file
   path; "use only these facts, keep `unchecked` visible"; the page order; the
   figure rules below; and the steps "Artifact quickstart with intent `other`,
   load `artifact-design` and `artifact-diagramming`, write the HTML to the
   scratchpad, check each SVG parses as XML, publish, return the URL and what
   it could not fit."
3. Figure rules: one column per process band, one color per band across all
   figures, boxes labeled with ID, name, thread and trigger, arrows labeled
   `ID name rate`, edges that write to DDS or another process drawn unlike
   in-process edges, and each arrow ID linked to its data dictionary row.
4. When it returns, give the user the link and its notes. When the page belongs
   in a project's docs, follow `mn-organizing-project-docs` instead; for a page
   rebuilt from code, use `mn-tracing-system-stacks`' `scripts/svg_kit.py` and
   its screenshot check.

## Example

[references/example-rko-lio.md](references/example-rko-lio.md) is a full
answer for one question: "how does live RKO-LIO in our Rerun viewer work, what
do we send it, what comes back, at what rate, and how is it rendered?" Read it
for the level of detail: a library drawn as its own box, every row filled with
shape, dtype, units, frame and meaning, and the arrow IDs reused in the
answers, the cards and the chains.
