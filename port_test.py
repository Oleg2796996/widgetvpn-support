import serial
import time

ports = ['COM6', 'COM8']
results = {}

for port in ports:
    print(f"Testing {port}...")
    try:
        # In WSL2, pyserial can open 'COMx' directly by passing it to the Serial constructor
        with serial.Serial(port, 115200, timeout=1) as ser:
            # Send a nudge to trigger response
            ser.write(b'\r\n')
            time.sleep(0.5)
            data = ser.read(100).decode('utf-8', errors='replace')
            results[port] = data
            print(f"SUCCESS {port}: {data[:50]}...")
    except Exception as e:
        results[port] = f"ERROR: {str(e)}"
        print(f"FAILED {port}: {e}")

print("\n--- FINAL SUMMARY ---")
for port, val in results.items():
    print(f"{port}: {val}")
