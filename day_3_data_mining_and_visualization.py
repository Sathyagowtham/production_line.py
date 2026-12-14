import simpy
import random
import pandas as pd
import matplotlib.pyplot as plt

RANDOM_SEED = 42
SIM_TIME = 180

class FlexibleFactory:
    def __init__(self, env):
        self.env = env
        self.soldering = simpy.Resource(env, capacity=1)
        self.insp_fast = simpy.Resource(env, capacity=1)
        self.insp_std = simpy.Resource(env, capacity=1)
        self.fast_broken = False
        self.breakdown_intervals = []
        self.logs = []

    def breakdown_process(self):
        while True:
            yield self.env.timeout(random.expovariate(1.0 / 45.0))
            down_start = self.env.now
            self.fast_broken = True
            yield self.env.timeout(random.uniform(15.0, 25.0))
            self.fast_broken = False
            self.breakdown_intervals.append((down_start, self.env.now))

def intelligent_sensor_agent(env, unit_id, factory):
    arrival = env.now
    with factory.soldering.request() as req:
        yield req
        yield env.timeout(random.uniform(2.0, 3.5))

    fast_load = len(factory.insp_fast.queue) + factory.insp_fast.count
    std_load = len(factory.insp_std.queue) + factory.insp_std.count

    if not factory.fast_broken and fast_load <= std_load:
        chosen_name = "Inspection_Fast"
        chosen_machine = factory.insp_fast
        proc_time = random.uniform(4.0, 5.0)
    else:
        chosen_name = "Inspection_Standard"
        chosen_machine = factory.insp_std
        proc_time = random.uniform(5.0, 7.0)

    with chosen_machine.request() as req:
        yield req
        yield env.timeout(proc_time)

    factory.logs.append({
        "unit_id": unit_id,
        "arrival": round(arrival, 2),
        "completion": round(env.now, 2),
        "route": chosen_name,
        "lead_time": round(env.now - arrival, 2)
    })

def production_source(env, factory):
    unit_id = 0
    while True:
        yield env.timeout(random.expovariate(1.0 / 3.2))
        unit_id += 1
        env.process(intelligent_sensor_agent(env, f"Unit-{unit_id:03d}", factory))

if __name__ == "__main__":
    # 1. Run Simulation
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    factory = FlexibleFactory(env)
    env.process(factory.breakdown_process())
    env.process(production_source(env, factory))
    env.run(until=SIM_TIME)

    # 2. Data Mining with Pandas
    df = pd.DataFrame(factory.logs)
    df.to_csv("production_logs.csv", index=False)

    print("=== PRODUCTION KPI SUMMARY BY ROUTE ===")
    summary = df.groupby("route")["lead_time"].agg(
        units_processed="count",
        mean_lead_time="mean",
        p95_lead_time=lambda x: x.quantile(0.95),
        max_lead_time="max"
    ).round(2)
    print(summary)

    # 3. Engineering Visualization
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), gridspec_kw={"height_ratios": [2, 1]})

    for route, color in [("Inspection_Fast", "#1f77b4"), ("Inspection_Standard", "#ff7f0e")]:
        subset = df[df["route"] == route]
        ax1.scatter(subset["completion"], subset["lead_time"], label=route, color=color, alpha=0.85, s=45)

    for i, (start, end) in enumerate(factory.breakdown_intervals):
        ax1.axvspan(start, end, color="red", alpha=0.15, label="Fast Machine Breakdown" if i == 0 else "")

    ax1.set_title("Flexible Production Line: Lead Time & Dynamic Rerouting Under Machine Breakdowns")
    ax1.set_xlabel("Simulation Time (minutes)")
    ax1.set_ylabel("Unit Lead Time (minutes)")
    ax1.legend()
    ax1.grid(True, linestyle="--", alpha=0.5)

    df.boxplot(column="lead_time", by="route", ax=ax2, grid=False)
    ax2.set_title("Lead Time Distribution by Station")
    ax2.set_xlabel("")
    ax2.set_ylabel("Lead Time (mins)")
    plt.suptitle("")
    plt.tight_layout()
    plt.savefig("bottleneck_analysis.png", dpi=150)
    plt.show()