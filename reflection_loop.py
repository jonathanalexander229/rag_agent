"""
Critique-Reflection Loop Implementation
Inspired by IBM Granite's approach for self-improving agent responses
"""

import json
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class StepResult(Enum):
    SUCCESS = "##YES##"
    FAILURE = "##NO##"


class GoalStatus(Enum):
    ACHIEVED = "##YES##"
    NOT_YET = "##NOT YET##"
    TERMINATE = "##TERMINATE##"


@dataclass
class ExecutionStep:
    instruction: str
    output: str
    success: bool
    timestamp: str


@dataclass
class ReflectionState:
    goal: str
    plan: List[str]
    steps_taken: List[ExecutionStep]
    current_step: int
    information_gathered: List[str]


class ReflectionLoop:
    """Implements the critique-reflection loop for self-improving agent execution"""
    
    def __init__(self, llm_client):
        self.llm_client = llm_client
        self.step_critic_prompt = self._build_step_critic_prompt()
        self.goal_judge_prompt = self._build_goal_judge_prompt()
        self.reflection_assistant_prompt = self._build_reflection_prompt()
    
    def _build_step_critic_prompt(self) -> str:
        return """You are a step critic. Your job is to evaluate if a previous instruction was completed successfully.

The previous instruction was: {last_step}
The output of that instruction was: {last_output}

Evaluate if the output completely satisfies the instruction:
- If the output properly fulfills the instruction, reply with ##YES##
- If the output contains phrases like 'I'm sorry but...' or doesn't contain the requested information, reply with ##NO## followed by the reason why

Examples:
- Instruction: "List companies that use AI"
- Good output: "Here are companies that use AI: Google, Microsoft, OpenAI..." → ##YES##
- Bad output: "I'm sorry but I cannot find companies that use AI" → ##NO## - No list was provided

Your response: Either ##YES## or ##NO## [reason]"""

    def _build_goal_judge_prompt(self) -> str:
        return """You are a goal judge. Your job is to determine if the ultimate goal has been fully achieved.

**STRICT INSTRUCTIONS:**
- Provide exactly one response: either **##YES##** or **##NOT YET##**
- If ANY part of the goal remains unfulfilled, respond with **##NOT YET##**
- Only if EVERY requirement has been met, respond with **##YES##**
- Be concise (1-2 sentences explanation)

**INPUT (JSON):**
{
    "Goal": "The ultimate objective to fulfill",
    "Plan": "The plan to achieve the goal", 
    "Information Gathered": "All information collected so far"
}

**RESPONSE FORMAT:**
##YES## or ##NOT YET##
Explanation: [Brief reason for decision]"""

    def _build_reflection_prompt(self) -> str:
        return """You are a strategic planner. Your job is to determine the next step in executing a plan.

You receive JSON data about the current state and must provide the single next instruction.

**JSON Structure:**
{
    "Goal": "Original objective from user",
    "Plan": "Array of planned steps", 
    "Last Step": "Most recent action taken",
    "Last Step Output": "Result of last step (success/failure)",
    "Steps Taken": "Chronological list of completed steps"
}

**Guidelines:**
1. If last step failed (##NO##), refine the instruction to avoid repeating mistakes
2. If last step succeeded (##YES##), proceed to next logical step in plan
3. Use context from previous steps to inform your decision

**Restrictions:**
1. Provide only a single instruction/step
2. Don't attempt to solve the problem yourself
3. Focus on what the execution agent should do next

**Example Response:**
"Search for authentication-related files in the codebase and analyze their implementation patterns"

Your response should be a single, clear instruction."""

    async def critique_step(self, last_step: str, last_output: str) -> Tuple[bool, str]:
        """
        Evaluates if the last step was completed successfully
        Returns: (success: bool, explanation: str)
        """
        prompt = self.step_critic_prompt.format(
            last_step=last_step,
            last_output=last_output
        )
        
        response = await self.llm_client.generate_response(prompt)
        
        if "##YES##" in response:
            return True, response
        elif "##NO##" in response:
            return False, response
        else:
            # Fallback evaluation
            return self._fallback_step_evaluation(last_output), response
    
    async def judge_goal_completion(self, goal: str, plan: List[str], 
                                  information_gathered: List[str]) -> Tuple[GoalStatus, str]:
        """
        Determines if the overall goal has been achieved
        Returns: (status: GoalStatus, explanation: str)
        """
        goal_data = {
            "Goal": goal,
            "Plan": plan,
            "Information Gathered": information_gathered
        }
        
        prompt = self.goal_judge_prompt.format(json.dumps(goal_data, indent=2))
        response = await self.llm_client.generate_response(prompt)
        
        if "##YES##" in response:
            return GoalStatus.ACHIEVED, response
        elif "##NOT YET##" in response:
            return GoalStatus.NOT_YET, response
        else:
            return GoalStatus.NOT_YET, "Unable to determine goal status"
    
    async def reflect_and_plan_next_step(self, state: ReflectionState) -> Optional[str]:
        """
        Reflects on progress and determines the next step
        Returns: Next instruction or None if should terminate
        """
        # Prepare reflection data
        last_step_info = ""
        last_output = ""
        
        if state.steps_taken:
            last_step = state.steps_taken[-1]
            last_step_info = f"Previous step: {last_step.instruction}"
            last_output = last_step.output
            if not last_step.success:
                last_step_info = f"Previous step failed: {last_step.instruction}. It was not accomplished satisfactorily."
        
        reflection_data = {
            "Goal": state.goal,
            "Plan": state.plan,
            "Last Step": last_step_info,
            "Last Step Output": last_output,
            "Steps Taken": [step.instruction for step in state.steps_taken if step.success]
        }
        
        prompt = self.reflection_assistant_prompt + f"\n\nJSON Data:\n{json.dumps(reflection_data, indent=2)}"
        response = await self.llm_client.generate_response(prompt)
        
        if "##TERMINATE##" in response:
            return None
        
        # Extract the instruction from the response
        instruction = self._extract_instruction(response)
        return instruction
    
    def _fallback_step_evaluation(self, output: str) -> bool:
        """Fallback heuristic for step evaluation when LLM response is unclear"""
        failure_indicators = [
            "i'm sorry",
            "i cannot",
            "unable to",
            "not available",
            "not found",
            "error",
            "failed"
        ]
        
        output_lower = output.lower()
        return not any(indicator in output_lower for indicator in failure_indicators)
    
    def _extract_instruction(self, response: str) -> str:
        """Extract the actual instruction from the reflection response"""
        # Remove common prefixes and clean up the response
        lines = response.strip().split('\n')
        
        # Find the most substantial line that looks like an instruction
        for line in lines:
            line = line.strip()
            if len(line) > 20 and not line.startswith(('##', 'Explanation:', 'Response:')):
                return line
        
        # Fallback: return the full response cleaned up
        return response.strip()


class ExecutionOrchestrator:
    """Orchestrates the execution of steps with reflection loops"""
    
    def __init__(self, reflection_loop: ReflectionLoop, max_steps: int = 6):
        self.reflection_loop = reflection_loop
        self.max_steps = max_steps
    
    async def execute_with_reflection(self, goal: str, plan: List[str], 
                                    executor_func) -> Tuple[bool, List[str], List[ExecutionStep]]:
        """
        Execute a plan with reflection loops
        
        Args:
            goal: The ultimate objective
            plan: List of planned steps
            executor_func: Async function that executes a single step
            
        Returns:
            (success: bool, information_gathered: List[str], steps_taken: List[ExecutionStep])
        """
        state = ReflectionState(
            goal=goal,
            plan=plan,
            steps_taken=[],
            current_step=0,
            information_gathered=[]
        )
        
        for iteration in range(self.max_steps):
            # Determine next step
            if iteration == 0:
                # First step from the plan
                instruction = plan[0] if plan else goal
            else:
                # Get next step through reflection
                instruction = await self.reflection_loop.reflect_and_plan_next_step(state)
                if instruction is None:
                    break  # Termination signal
            
            # Execute the step
            try:
                output = await executor_func(instruction, state.information_gathered)
            except Exception as e:
                output = f"Error executing step: {str(e)}"
            
            # Critique the step
            step_success, critique_explanation = await self.reflection_loop.critique_step(
                instruction, output
            )
            
            # Record the step
            from datetime import datetime
            step = ExecutionStep(
                instruction=instruction,
                output=output,
                success=step_success,
                timestamp=datetime.now().isoformat()
            )
            state.steps_taken.append(step)
            
            # If step succeeded, add to information gathered
            if step_success:
                state.information_gathered.append(output)
                state.current_step += 1
            
            # Check if goal is achieved
            goal_status, goal_explanation = await self.reflection_loop.judge_goal_completion(
                state.goal, state.plan, state.information_gathered
            )
            
            if goal_status == GoalStatus.ACHIEVED:
                return True, state.information_gathered, state.steps_taken
        
        # Max iterations reached
        return False, state.information_gathered, state.steps_taken