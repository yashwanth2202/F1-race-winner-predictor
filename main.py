import sys
import subprocess

def run_step(script_path):
    print(f"\n--- Running {script_path} ---")
    result = subprocess.run([sys.executable, script_path], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error running {script_path}:")
        print(result.stderr)
        sys.exit(1)
    else:
        print(result.stdout)

if __name__ == "__main__":
    print("Starting F1 Race Winner Predictor Pipeline")
    
    # 1. Ingestion
    run_step("src/data/ingestion.py")
    
    # 2. Preprocessing
    run_step("src/data/preprocessing.py")
    
    # 3. Training
    run_step("src/models/train.py")
    
    # 4. Prediction Demo
    run_step("src/models/predict.py")
    
    print("\nPipeline Complete!")
