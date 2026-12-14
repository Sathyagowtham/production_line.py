import simpy
import random

RANDOM_SEED = 42
SIM_TIME = 180  # 3-hour shift

class FlexibleFactory:
    def __init__(self, env):
        self.env = env
        self.soldering = simpy.Resource(env, capacity=1)
        # Two parallel inspection machines with different speeds
        self.insp_fast = simpy.Resource(env, capacity=1)
        self.insp_std = simpy.Resource(env, capacity=1)
        self.fast_broken = False
        self.logs = []

    def breakdown_process(self):
        """Simulates unexpected breakdowns on the fast inspection machine."""
        while True:
            yield self.env.timeout(random.expovariate(1.0 / 45.0))
            self.fast_broken = True
            print(f"[{self.env.now:6.2f} min] ALERT: Inspection_Fast BROKE DOWN!")
            
            yield self.env.timeout(random.uniform(15.0, 25.0))
            self.fast_broken = False
            print(f"[{self.env.now:6.2f} min] FIXED: Inspection_Fast is back online.")

def intelligent_sensor_agent(env, unit_id, factory):
    arrival = env.now
    
    # Stage 1: Soldering
    with factory.soldering.request() as req:
        yield req
        yield env.timeout(random.uniform(2.0, 3.5))
        
    # Stage 2: Agent Decision Logic (Dynamic Routing)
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
        
    lead_time = env.now - arrival
    factory.logs.append({
        "unit_id": unit_id,
        "arrival": round(arrival, 2),
        "completion": round(env.now, 2),
        "route": chosen_name,
        "lead_time": round(lead_time, 2)
    })

def production_source(env, factory):
    unit_id = 0
    while True:
        yield env.timeout(random.expovariate(1.0 / 3.2))
        unit_id += 1
        env.process(intelligent_sensor_agent(env, f"Unit-{unit_id:03d}", factory))

if __name__ == "__main__":
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    factory = FlexibleFactory(env)

    env.process(factory.breakdown_process())
    env.process(production_source(env, factory))
    env.run(until=SIM_TIME)

    fast_count = sum(1 for x in factory.logs if x["route"] == "Inspection_Fast")
    std_count = sum(1 for x in factory.logs if x["route"] == "Inspection_Standard")
    avg_lt = sum(x["lead_time"] for x in factory.logs) / len(factory.logs)

    print("-" * 50)
    print(f"Total Completed: {len(factory.logs)} units")
    print(f"Routed to Fast: {fast_count} | Routed to Standard: {std_count}")
    print(f"Average Lead Time: {avg_lt:.2f} mins")