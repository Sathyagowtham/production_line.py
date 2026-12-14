import simpy
import random

RANDOM_SEED = 42
SIM_TIME = 120  # minutes

def sensor_unit(env, name, soldering_station, inspection_station, wait_times):
    arrival_time = env.now
    
    # Step 1: Soldering Station (fast: 2-4 mins)
    with soldering_station.request() as req:
        yield req
        yield env.timeout(random.uniform(2.0, 4.0))
        
    # Step 2: Optical Inspection Station (slower bottleneck: 4-7 mins)
    with inspection_station.request() as req:
        yield req
        yield env.timeout(random.uniform(4.0, 7.0))
        
    total_time = env.now - arrival_time
    wait_times.append(total_time)

def source(env, soldering_station, inspection_station, wait_times):
    i = 0
    while True:
        yield env.timeout(random.expovariate(1.0 / 3.5))  # New unit every ~3.5 mins
        i += 1
        env.process(sensor_unit(env, f"Unit-{i}", soldering_station, inspection_station, wait_times))

if __name__ == "__main__":
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    soldering = simpy.Resource(env, capacity=1)
    inspection = simpy.Resource(env, capacity=1)
    lead_times = []

    env.process(source(env, soldering, inspection, lead_times))
    env.run(until=SIM_TIME)

    print(f"Completed units: {len(lead_times)}")
    print(f"Average lead time: {sum(lead_times)/len(lead_times):.2f} mins")