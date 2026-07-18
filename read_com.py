import serial
import time

try:
    ser = serial.Serial('COM9', 115200, timeout=1)
    print("Connected to COM9")
    for _ in range(100):
        line = ser.readline().decode('utf-8', errors='replace')
        if line:
            print(line.strip())
    ser.close()
except Exception as e:
    print(f"Error: {e}")
