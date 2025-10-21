import os
import uuid
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import json
import re


# Base Agent
class BaseAgent:
    def __init__(self, name):
        self.name = name

    def log(self, message):
        print(f"[{self.name}] {message}")

    def run(self, task, context):
        raise NotImplementedError

# Planner Agent
class PlannerAgent:
    def __init__(self):
        self.last_clarifications = {}

    def extract_time_period(self, text):
        text = text.lower()
        patterns = [
            r"last\s+\d+\s+quarters?",
            r"past\s+\d+\s+quarters?",
            r"last\s+\d+\s+months?",
            r"past\s+\d+\s+months?",
            r"last\s+year",
            r"this\s+year",
            r"past\s+year",
            r"\b\d{4}\b" 
        ]
        for p in patterns:
            match = re.search(p, text)
            if match:
                return match.group(0)
        return None

    def extract_data_type(self, text):
        keywords = {
            "revenue": ["revenue", "sales", "turnover"],
            "profit": ["profit", "income", "gain"],
            "loss": ["loss", "deficit", "negative income"],
            "financial": ["financial", "performance", "results"]
        }

        text = text.lower()
        for key, variants in keywords.items():
            for word in variants:
                if word in text:
                    return key
        return None
    
    def plan(self, request: str, context: dict = None):
        request_lower = request.lower()
        clarifications = []

        # Extracting details from user request
        time_period = self.extract_time_period(request_lower)
        data_type = self.extract_data_type(request_lower)

        # Loading existing context (from live_conversation)
        if context:
            if not time_period and context.get("time_period"):
                time_period = context["time_period"]
            if not data_type and context.get("data_focus"):
                data_type = context["data_focus"]

        # Using saved clarifications if still missing
        if not time_period and "time_period" in self.last_clarifications:
            time_period = self.last_clarifications["time_period"]
        if not data_type and "data_type" in self.last_clarifications:
            data_type = self.last_clarifications["data_type"]

        # Asking for clarification only if both are missing
        if not time_period:
            clarifications.append("Which time period should I analyze? (e.g., last 3 quarters, last year)")
        if not data_type:
            clarifications.append("Which data should I focus on? (e.g., revenue, sales, profit, loss)")

        if clarifications:
            return {"clarification_needed": True, "questions": clarifications}

        # Store the latest clarifications for future context
        self.last_clarifications["time_period"] = time_period
        self.last_clarifications["data_type"] = data_type

        # Define task flow
        tasks = [
            {"id": "t1", "role": "retriever", "instruction": f"Fetch {time_period} {data_type} data"},
            {"id": "t2", "role": "analyst", "instruction": "Compute growth and trends", "depends_on": ["t1"]},
            {"id": "t3", "role": "visualizer", "instruction": "Create chart", "depends_on": ["t2"]},
            {"id": "t4", "role": "summarizer", "instruction": "Summarize results", "depends_on": ["t2", "t3"]}
        ]
        return {"clarification_needed": False, "tasks": tasks}

# Retriever Agent
class RetrieverAgent(BaseAgent):
    def __init__(self):
        super().__init__("RetrieverAgent")

    def generate_mock_data(self, data_type, period):
        """Simulate financial-like data depending on type and period."""
        if "month" in period:
            periods = [f"2025-M{i}" for i in range(1, 4)]
        elif "year" in period:
            periods = [f"2024-Q{i}" for i in range(1, 5)]
        else:
            periods = ["2024-Q4", "2025-Q1", "2025-Q2"]

        base_values = {
            "revenue": [9_800_000, 10_400_000, 9_900_000, 10_200_000],
            "profit": [1_200_000, 1_450_000, 1_300_000, 1_500_000],
            "loss": [200_000, 180_000, 250_000, 210_000],
            "financial": [9_800_000, 10_400_000, 9_900_000, 10_200_000],
            "sales": [8_500_000, 9_000_000, 9_200_000, 9_500_000],
        }

        # Clip values to match number of periods
        metric = base_values.get(data_type, base_values["financial"])[:len(periods)]
        gross_margin = [0.31, 0.34, 0.30, 0.33][:len(periods)]

        data = {
            "period": periods,
            "value": metric,
            "gross_margin": gross_margin
        }

        return pd.DataFrame(data)

    def run(self, task, context):
        self.log("Fetching data...")
        planner_context = context.get("planner_context", {})
        data_type = planner_context.get("data_type", "financial")
        time_period = planner_context.get("time_period", "last 3 quarters")

        df = self.generate_mock_data(data_type, time_period)
        df.rename(columns={"period": "quarter", "value": "revenue"}, inplace=True)

        self.log(f"Fetched {data_type} data for {time_period}.")
        return {
            "data": df,
            "data_type": data_type,
            "time_period": time_period,
            "provenance": ["internal.financials_table"],
            "status": "done"
        }

# Analyst Agent
class AnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__("AnalystAgent")

    def run(self, task, context):
        self.log("Analyzing financial trends...")
        df = context["t1"]["data"].copy()

        df["revenue_change_pct"] = df["revenue"].pct_change() * 100
        df["gross_margin_change"] = df["gross_margin"].diff() * 100

        trend_summary = []
        for i in range(1, len(df)):
            change = df.loc[i, "revenue_change_pct"]
            quarter = df.loc[i, "quarter"]
            trend_summary.append(f"Revenue changed {change:.2f}% in {quarter} compared to previous quarter.")

        analysis = {
            "data": df,
            "trend_summary": trend_summary,
            "confidence": 0.95,
            "status": "done"
        }
        self.log("Trend analysis complete.")
        return analysis

# Visualizer Agent
class VisualizerAgent(BaseAgent):
    def __init__(self, output_dir="charts"):
        super().__init__("VisualizerAgent")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def run(self, task, context):
        self.log("Generating chart...")
        df = context["t2"]["data"]
        #using matplotlib to create a line chart
        plt.figure(figsize=(8, 5))
        plt.plot(df["quarter"], df["revenue"], marker="o", label="Revenue ($)")
        plt.plot(df["quarter"], df["gross_margin"] * 100, marker="s", label="Gross Margin (%)")
        plt.title("Quarterly Financial Trends")
        plt.xlabel("Quarter")
        plt.ylabel("Value")
        plt.legend()
        plt.grid(True)

        filename = f"{self.output_dir}/financial_trends_{uuid.uuid4().hex[:8]}.png"
        plt.savefig(filename, bbox_inches="tight")
        plt.close()

        self.log(f"Chart saved to {filename}")
        return {"chart_path": filename, "caption": "Revenue and gross margin over the last 3 quarters."}

# Summarizer Agent
class SummarizerAgent(BaseAgent):
    def __init__(self):
        super().__init__("SummarizerAgent")

    def run(self, task, context):
        self.log("Creating summary report...")

        analysis = context["t2"]
        visual = context["t3"]
        df = analysis["data"]

        recent_change = df.iloc[-1]["revenue_change_pct"]
        summary = (
            f"Over the last 3 quarters, revenue showed a {recent_change:.2f}% "
            f"change in the most recent quarter, with gross margin "
            f"at {df.iloc[-1]['gross_margin']*100:.1f}%.\n\n"
            f"Key observations:\n- {analysis['trend_summary'][0]}\n"
            f"- {analysis['trend_summary'][1]}"
        )

        self.log("Summary generated.")
        return {
            "summary": summary,
            "chart_path": visual["chart_path"],
            "confidence": analysis["confidence"],
            "provenance": context["t1"]["provenance"]
        }

# Aggregator
class Aggregator:
    def __init__(self):
        self.name = "Aggregator"

    def log(self, message):
        print(f"[{self.name}] {message}")

    def aggregate(self, context):
        self.log("Aggregating final results...")

        summary = context["t4"]["summary"]
        chart = context["t4"]["chart_path"]
        provenance = context["t4"]["provenance"]

        final_output = {
            "executive_summary": summary,
            "chart": chart,
            "provenance": provenance,
            "timestamp": datetime.now().isoformat()
        }

        self.log("Aggregation complete.")
        return final_output

# Orchestrator
class Orchestrator:
    def __init__(self):
        self.agents = {
            "planner": PlannerAgent(),
            "retriever": RetrieverAgent(),
            "analyst": AnalystAgent(),
            "visualizer": VisualizerAgent(),
            "summarizer": SummarizerAgent()
        }
        self.aggregator = Aggregator()

    def orchestrate(self, request, context=None):
        if context is None:
            context = {}

        while True:
            plan_result = self.agents["planner"].plan(request, context)

            if plan_result.get("clarification_needed"):
                for q in plan_result["questions"]:
                    answer = input(f"{q} ")
                    if "time" in q.lower():
                        self.agents["planner"].last_clarifications["time_period"] = answer
                        context["time_period"] = answer
                    elif "data" in q.lower():
                        self.agents["planner"].last_clarifications["data_type"] = answer
                        context["data_focus"] = answer
                    request += f" {answer}"
                print("Proceeding with updated request...\n")
            else:
                tasks = plan_result["tasks"]
                context["planner_context"] = self.agents["planner"].last_clarifications
                break

        for task in tasks:
            print(f"Running {task['role']} agent...")
            agent = self.agents[task["role"]]
            result = agent.run(task, context)
            context[task["id"]] = result
            print(f"{task['role']} completed.\n")

        return self.aggregator.aggregate(context)


    def live_conversation(self):
        print("\nEntering Live Conversation Mode. Type 'exit' to quit.\n")

        user_name = input("What's your name? ")
        print(f"Hello {user_name}! Let's begin your analysis session.\n")

        context = {
            "user_name": user_name,
            "time_period": None,
            "data_focus": None
        }

        while True:
            # Ask for missing details only if needed
            if context["time_period"] is None:
                context["time_period"] = input(
                    "Which time period should I analyze? (e.g., last 3 quarters, last year) "
                ).strip()
            if context["data_focus"] is None:
                context["data_focus"] = input(
                    "Which data should I focus on? (e.g., revenue, sales, profit, loss) "
                ).strip()

            # Build request for orchestration
            user_request = f"Analyze {context['data_focus']} for {context['time_period']}."
            print("\nProceeding with updated request...\n")

            final_result = self.orchestrate(user_request,context)

            # Display results
            print("\nOrchestrator Result:")
            print(json.dumps(final_result, indent=2))
            if final_result.get("chart"):
                print(f"\nChart saved at: {final_result['chart']}\n")

            # Ask for next step
            user_input = input(
                f"\n({context['user_name']}, type 'exit' to quit or describe your next request): "
            ).strip()

            if user_input.lower() in ["exit", "quit"]:
                print("Exiting live conversation mode. Goodbye!")
                break

            # If user says “new”, “another”, etc., reset the context
            if any(word in user_input.lower() for word in ["new", "another", "different", "switch"]):
                print("Got it, starting a new analysis session.\n")
                context["time_period"] = None
                context["data_focus"] = None
                continue

            # If user mentions new focus/time directly, update it smartly
            if "year" in user_input.lower() or "quarter" in user_input.lower() or "month" in user_input.lower():
                context["time_period"] = user_input
            elif any(word in user_input.lower() for word in ["sales", "revenue", "profit", "loss"]):
                context["data_focus"] = user_input

            # Otherwise, just reuse old context
            print(f"Using last context: analyzing {context['data_focus']} for {context['time_period']}.\n")

def run_single_analysis(orchestrator):
    """
    Runs the single-run orchestration flow.
    Allows user to input a single request and refine it interactively.
    """
    context = {
        "user_name": None,
        "time_period": None,
        "data_focus": None
    }

    user_request = input("Enter your analysis request: ")
    final_result = orchestrator.orchestrate(user_request, context)

    print("\n=== FINAL OUTPUT ===")
    print(json.dumps(final_result, indent=2))
    print(f"\nChart saved at: {final_result['chart']}")

    while True:
        refine = input("\nWould you like to refine your request? (yes/no): ").strip().lower()
        if refine == "yes":
            new_request = input("Enter your refined request: ")

            # Reuse the existing context — Planner will only ask missing info if needed
            final_result = orchestrator.orchestrate(new_request, context)

            print("\n=== UPDATED OUTPUT ===")
            print(json.dumps(final_result, indent=2))
            print(f"\nChart saved at: {final_result['chart']}")
        else:
            print("Done. Exiting.")
            break


# Demo Run
if __name__ == "__main__":
    orchestrator = Orchestrator()

    print("Choose mode:")
    print("1: Single run")
    print("2: Live conversation mode")
    mode = input("Select (1 or 2): ").strip()

    if mode == "2":
        orchestrator.live_conversation()
    else:
        run_single_analysis(orchestrator)
