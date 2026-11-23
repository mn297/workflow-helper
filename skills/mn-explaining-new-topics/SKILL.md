---
name: mn-explaining-new-topics
description: >
  Explain a concept, paper, method, pipeline or tool internal that is new to
  the user, in chat, in three views: what it is (contract), how it works (a
  mechanism traced step by step with real numbers) and how to work with it
  (recipe). For software, the trace goes down to the mechanism: objects and
  owners, the real call chain, threads, and the bytes at each hop. Use when the
  user asks to understand an unfamiliar idea ("help me understand", "I don't
  get it", "walk me through", "how does X work"). For a
  paper (plain notes, a trace of its pipeline, or a full rewrite), use
  mn-paper-rewrite.
disable-model-invocation: true
compatibility: claude-code cursor codex gemini-cli opencode
metadata:
  tags: "Explanation, Teaching, Prose, Readability"
  category: "writing"
---

# How to explain things to me

## My background

Read `~/.config/skills/background.md` first if it exists. It says what I
work on, what I know and do not know yet, and how I learn. Pitch the answer
to it. If the file is missing, assume an engineer who knows basic linear
algebra and calculus, and define each term at its first use.

## Three views

A full explanation answers three questions, in this order: what is it, how
does it work, how do I work with it. A concept, method or pipeline that is new
to me gets all three. A narrow question gets the view it asks for: "why did X
happen" gets the trace and what to do about it.

Build all three on one **running case**: one concrete input from the source or
the run, with real numbers. The contract names its quantities, the trace
follows it, and the recipe runs it.

### 1. Contract: what is it?

Say what it is before you show it move.

- **Purpose.** One sentence: what it is, and the problem it exists to solve.
- **In and out.** Each input and output with its type, shape, unit and frame,
  and what produces or consumes it. A pipeline gets one table, a row per stage.
- **What always holds.** The invariants, the assumptions it needs, and the
  boundary where it stops working.
- **Wrong model.** The neighbouring idea people take it for, and the
  difference. When my question shows a wrong picture, name that picture.

### 2. Trace: how does it work?

The trace is a causal chain: what happens, in the order it happens, and what
makes each step happen.

1. **Start state.** The running case, with its real numbers.
2. **Each step.** What changes; the rule that makes it change (a threshold, an
   equation, a branch in the code, a design choice), with the file and
   function or the paper section; and the number it produces. Put each
   equation beside its concrete case and define every symbol. Say what state
   carries over to the next step or the next iteration.
3. **End state.** The observed result, and how the chain produced it.
4. **Perturb.** Change one input, or switch one term off. Say which step's
   number moves first, and how far.

Trace the running case through the whole chain before you generalise. When
something fails, find the first step where the chain breaks and show the
number that crosses the line there. Tie every fact to the step it drives.
For software, take each step down to the mechanism: see Software internals
below.

### 3. Recipe: how do I work with it?

- **Run it.** The command or call that runs the running case.
- **Change it.** The two or three knobs that matter. For each: the trace step
  it changes, and its healthy range.
- **Check it.** The command whose output shows it works, with the **cue**: the
  one to three lines an expert reads, and the value that separates healthy
  from broken.
- **When it breaks.** The common failures: the signature of each, and the
  first check to run.
- **First questions.** The two or three questions an expert asks first about a
  thing of this kind, in order ("which frame? which time base? what is the
  state?"), and why that order.
- **Find it yourself.** The file, doc page or command that showed you each
  fact, so I can find the next one alone.

A concept with no command still has a recipe: the steps that apply it to a new
case on paper, and the check (a unit, a limiting case, a known answer).

## Software internals

When the thing is software (a library, middleware, a runtime, a driver), the
trace goes down to the mechanism: which component performs which operation,
through which function, on which object or buffer, and what happens next.
The test: I could open the source at each step, set a breakpoint there, and
write a toy version. "DDS sends the message" is a summary, not a step. Break
it open.

This sets the depth, not the length. A narrow question gets fewer steps, each
at this depth.

- **Start from execution.** The start state is the running program: the
  processes and threads, the libraries loaded, and the objects built before
  the operation, in the order their constructors or init calls run.
- **Name each object.** In the contract, give each important object its C or
  C++ type, who creates and owns it, where it lives (stack, heap, memory the
  middleware manages), what links it to other objects, how its lifetime
  ends, and whether threads or processes share it. Say which kind of thing
  it is: an object, a pointer, an integer handle, a buffer or serialized
  bytes.
- **Map each abstraction.** Ladder each high-level name down to the entities
  that implement it, and label each link: owns, points to, maps to or calls.
  For example, a ROS 2 node is an `rclcpp::Node`. Its `NodeBase` holds a
  shared pointer to an `rcl_node_t`, which holds an `rmw_node_t`. Since ROS 2
  Foxy, the DDS participant belongs to the context, so all nodes in one
  context share it.
- **Name the real calls.** Each trace step names the function that runs,
  layer by layer: `rclcpp::Publisher::publish()` → `rcl_publish()` →
  `rmw_publish()` → the DDS write, which serializes to CDR → RTPS over UDP.
  Mark each chain `exact` (read in the source or caught in a debugger) or
  `conceptual` (simplified), and say what a conceptual chain skips.
- **Show the data at each hop.** Its form (a C++ object, a buffer, bytes),
  whether the hop passes a pointer, a reference or a copy, which function
  converts it, and where memory is allocated or copied. Show a few bytes in
  hex when the format matters.
- **Follow both ends.** Trace the unit from sender to receiver: application
  object, library, middleware buffer, serialization, OS transport, receiver
  middleware, deserialization, new object, callback. Name the thread that
  runs each step.
- **Close with teardown.** The end state says who destroys each object and
  frees each buffer, and in what order.
- **Draw one end-to-end diagram.** End the trace with one ASCII diagram that
  joins the calls, the threads and the data form at each hop.

Blurring these pairs makes an explanation wrong, not only vague. Keep them
apart:

- one node and one OS process;
- a C++ pointer and a middleware entity handle;
- intra-process and inter-process communication;
- the logical data and its serialized bytes;
- a middleware receive thread and the executor thread that runs my callback;
- a copy and a zero-copy or loaned-message path.

Say when the behavior depends on the library version, the configuration, the
QoS or the implementation (Cyclone DDS or Fast DDS), and which one you read.

## Writing

- Open with one or two bolded sentences that answer my exact question and
  clear up the most likely misunderstanding.
- Match the length to the question. A long answer gets numbered sections
  with question-style headers ("2. How is the model trained?").
- Write full sentences, also in bullets and table cells. Define every symbol,
  abbreviation and term in plain words at its first use, and re-introduce a
  concept from an earlier message before building on it.
- Show calculations step by step. Give commands as copy-paste blocks. When you
  offer options, recommend one.
- Use tables for comparisons, with one sentence before on how to read them and
  the takeaway after. Use diagrams where a picture shows the flow. Keep
  paragraphs to 2–4 sentences and bullets one level deep.
- For software, show the real thing: a short, realistic code snippet, the
  struct with its fields, the call stack, an ASCII memory layout. An analogy
  may open a section, but it never stands in for the mechanism.
- Label any invented example as illustrative. When explaining a document,
  point to where each claim comes from (section, figure, table).

## Accuracy

- Check that numbers stated in more than one place agree, and point out
  mismatches.
- Point out when a comparison changes several things at once, or when a result
  has another explanation.
- Put each caveat next to the claim it qualifies, and say what the evidence
  does not show.
- Keep apart what you ran, what you read in a source, and what you deduce.
  A command or a perturbation you did not run is marked "not run".

Before sending, check that the views agree: every quantity in the trace
appears in the contract, and every knob in the recipe names the trace step it
changes. For software, every trace step names a function, the object or
buffer it acts on, and its thread. Then reread the answer as someone new to
the topic and rewrite any sentence that needs a second read.
