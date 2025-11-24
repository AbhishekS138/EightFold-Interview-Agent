Design Decisions and Reasoning

Author: Abhishek Sahoo

1. High-Level Design Philosophy

The primary objective of this project was to implement an AI-powered Interview Practice Partner that demonstrates conversational quality, agentic behavior, intelligence, and adaptability. To achieve this, I focused on designing a system capable of interacting naturally with users while maintaining reliable structure and behavior that an interviewer would reasonably exhibit.

The assignment emphasizes the importance of conversation quality over mere functionality. Therefore, the agent was designed not only to ask questions, but to guide, redirect, challenge, and support the user as a real interviewer would.

A hybrid reasoning approach was chosen to ensure that the agent responds in a natural but predictable manner, while also handling difficult or unusual user behaviors effectively.

2. Hybrid Rule-Based and LLM Pipeline

A fully LLM-controlled agent is flexible but unpredictable. A purely rule-based agent is stable but robotic. To combine the strengths of both, this system uses:

Rule-based detection of refusals, off-topic answers, abrupt interjections, and confusion.

LLM-driven language generation for natural interviewer phrasing, follow-up questions, tone, and feedback.

A planner module for deciding what the agent should do next.

A short-term memory module to maintain session context.

This hybrid design ensures a stable system that behaves consistently while still producing natural conversation and adaptive interview behavior. It satisfies the assignment requirement that the agent demonstrate intelligent and agentic actions.

3. Stateful Interview Session

The agent maintains session-level context including:

Candidate name

Selected interview role

Current question

History of user responses and interviewer prompts

Indicators for refusal handling, confusion, or off-topic behavior

Round count and end-of-session triggers

Storing this information allows the agent to generate meaningful follow-up questions and coherent feedback. This is essential for creating a smooth interview flow and enabling adaptive behavior.

4. Topic Flow and Follow-Up Decisions

The agent uses a flexible topic-switching framework. Interview questions progress through technical, behavioral, and role-specific categories depending on:

The role selected by the user

The depth of the user’s responses

Signals from the user such as confusion or refusal

Users can explicitly request topic switching through commands like “switch”, and the agent may itself propose switching when the user is stuck.

Follow-up questions are structured around real interview techniques. When the user gives general or vague answers, the agent asks probing questions such as:

Clarifying personal role versus team effort

Asking for measurable outcomes

Asking for reasoning behind decisions

These follow-ups ensure that answers become more aligned with the STAR (Situation–Task–Action–Result) format, which is encouraged in the feedback phase.

5. Handling Difficult and Edge-Case User Types

The assignment describes several difficult user behaviors, and the system was designed with mechanisms to handle them:

Confused User

The system detects terms indicating confusion and responds by rephrasing the question, simplifying context, and offering additional hints.

Efficient User

The agent reduces verbosity, avoids digressions, and moves quickly through structured questions.

Chatty or Off-Topic User

Off-topic answers are acknowledged politely, followed by a guided redirection to the main question. Persistent digressions lead the agent to gently refocus the conversation.

Edge-Case User

When faced with refusal (“I don’t want to answer”), short dismissals, or content unrelated to the interview, the agent provides corrective coaching followed by actionable guidance. It may also offer an option to switch topics or to see an example.

This demonstrates adaptability, stability, and professional conversational handling under unusual conditions.

6. Coaching and Agentic Behavior

The agent is designed not only to assess but to guide the user. This includes:

Calling out weak or evasive answers constructively

Explaining how to improve clarity, structure, or depth

Demonstrating sample answers when prompted

Providing real-time micro-feedback before proceeding

Offering a choice between switching topics or seeing examples

These behaviors are intended to mirror real interview coaching and satisfy the assignment’s emphasis on agentic behavior.

7. Feedback Generation Design

The final feedback report is structured, detailed, and actionable. It includes evaluation of:

Communication clarity

Structure and organization of responses

Use of measurable outcomes

Appropriateness of examples

Tone and confidence

Areas of improvement and concrete suggestions

The feedback generation is intentionally designed as a separate mode to provide a focused, comprehensive summary of the candidate’s performance without distractions.

8. Architectural Choices and Modularity

The system uses a modular architecture composed of:

Monitor: Detects behavioral signals from user messages.

Planner: Decides the agent’s next action.

Executor: Generates responses using the LLM.

Memory: Stores session context.

Flow Manager: Orchestrates the conversation and timing.

This clear separation of concerns allows:

Easier debugging

Extendability (new roles, new personas, new refusal logic)

Stability in behavior independent of LLM wording variances

This modular design aligns well with modern agent architectures.

9. UI/UX Reasoning

A split-pane structure for clarity

A sticky answer box to ensure usability

A visible history pane to allow the user to reflect on past answers

Simplified controls and minimal clutter

Dark and light themes for comfort

The focus was to create a distraction-free environment where the candidate can think clearly and respond comfortably.

10. Rationale for Backend and API Layer

A simple API adapter was implemented to:

Easily switch between a stubbed model and a real LLM backend

Keep the frontend clean and focused on the UI and agent logic

Maintain compatibility with the assignment’s recommendation to use public models

This separation between UI and agent backend increases modularity and follows good engineering practice.

11. Safety Considerations

The agent was designed to avoid:

Identity inference

Harmful language

Inappropriate content or unsafe suggestions

Rule layers in the monitor and planner modules guard against unsafe or unintended behavior, ensuring professional communication.

12. Summary

This design was chosen to create an interview agent that is:

Conversational

Structured

Adaptive

Reliable

Coach-like rather than robotic

Able to handle complex and unpredictable user behaviors

The combination of modular architecture, hybrid reasoning, structured follow-ups, and adaptive coaching ensures that the agent meets the assignment’s evaluation criteria and provides a high-quality interactive interview experience.