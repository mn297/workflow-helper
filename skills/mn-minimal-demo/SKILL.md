---
name: mn-minimal-demo
disable-model-invocation: true
description: Build a tiny, runnable, concept-focused code demonstration that exposes the essential implementation, wiring, and execution flow without production architecture or unrelated complexity. Use when the user invokes minimal-demo or asks how a programming concept, feature, protocol, library mechanism, or system interaction works or is made through a minimal example.

---

# Minimal Demo

## Goal

Build a learning specimen, not a software product. Make the mechanism visible, the wiring explicit, and everything unrelated disappear.

## Workflow

1. Identify the exact concept or interaction the user wants to understand. Honor their requested language, framework, or technology. Otherwise, choose the simplest suitable stack, using existing project context when relevant.
2. Identify the essential participants, state, inputs, outputs, and connections. Choose the smallest complete demonstration that exposes them.
3. Implement the demo in the fewest sensible files. Keep separate processes or modules when their interaction is the concept. Prefer a direct, end-to-end execution path over artificial brevity.
4. Make the concept observable with a small input, console logs, a visible UI change, a request/response, or another concrete result. Include only the instrumentation that helps understanding.
5. Provide exact setup and run commands. If execution tools are available, run the demo and verify its behavior. Report actual results; label unverified or expected results as such.
6. Explain the execution flow in a few steps, naming the actual functions, files, and data passed between them. Point out the lines or operations that make the mechanism work.

## Rules

- Demonstrate one concept at a time. Do not build a full application around it.
- Include every essential piece of the wiring: imports, initialization, registration, connections, calls, callbacks, state changes, data flow, and entry points as applicable.
- Do not hide the mechanism behind a framework, helper, or magic placeholder. If the user is learning how a framework feature is used, use the real feature; if they are learning how it works internally, show a minimal underlying implementation and label any simplifications.
- Use real working APIs or protocols when their behavior is central. Mock only unrelated services; clearly label mocks and explain what they replace.
- Avoid unnecessary layers, design patterns, interfaces, classes, folder structures, build tools, dependencies, styling, configuration, authentication, databases, Docker, and infrastructure. Include any of these only when essential to the requested concept.
- Avoid pseudocode, omitted essential code, and unexplained placeholders. Never embed real secrets. Use environment variables for credentials when needed.
- Prefer readable names and short comments at important wiring points. Do not compress code at the expense of comprehension.
- Do not sacrifice correctness to hit an arbitrary file or line count. Minimal means nothing unnecessary, not incomplete.
- Do not modify an existing application just to demonstrate a concept. When working in a repository, keep the demo isolated from production code unless the user explicitly asks for integration.
- Keep theory brief. Mention significant educational simplifications and safety limitations without adding production features.

## Output

Use the following lightweight structure; omit sections that add no value.

1. **Concept:** One or two sentences explaining what the demo demonstrates.
2. **Demo:** Complete runnable code, with file names. Show a file tree only if multiple files make it useful. When working as a coding agent with file access, create the demo files in an isolated directory instead of merely describing them.
3. **Run:** Minimal prerequisites, installation and execution commands.
4. **Result:** Actual or clearly labeled expected observable output.
5. **Wiring:** A short numbered trace of execution, referring to the exact code that connects each participant. Add a tiny flow diagram only if it clarifies the interaction.

Stop when the requested mechanism is understandable and observable. Do not add optional enhancements, production architecture, or unrelated next steps unless asked.

## Examples of scope

- WebSocket: one server and one client sending and receiving a message; no chat application.
- Dependency injection: a dependency passed into its consumer; no DI container unless the container itself is the topic.
- React state internals: a miniature state store and update/render cycle, explicitly labeled as a teaching model, not React's exact implementation.
- AI tool calling: one model, one tool schema, one function, and the tool-call/result loop; no agent framework unless requested.
- RAG: a few documents, embedding, retrieval, and generation; no full document management system.
- Streaming: a producer and consumer with visible incremental chunks; no polished frontend.