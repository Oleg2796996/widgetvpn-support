# HLK-LD2410C Hardware Debug Checklist
## ESP32-S3 + LD2410C (5V, UART 256000 baud) - "0 bytes at ALL baud rates"

---

## Quick Reference: Pinout (Module Side)

The LD2410C module has a 6-pin header. Looking at the module with text facing up:

| Pin | Label | Function | Notes |
|-----|-------|----------|-------|
| 1 | VCC | 5V power input | 4.8-5.2V typical |
| 2 | GND | Ground | Common GND with ESP32 required |
| 3 | TX | UART TX (sensor sends out) | 5V logic level |
| 4 | RX | UART RX (sensor receives) | 5V logic level |
| 5 | OUT | Digital GPIO output | Active-high on presence |
| 6 | NC/RST | Not connected / Reset | Leave unconnected |

**Critical wiring rule (crossed connection):**
- Module TX (pin 3) -> ESP32-S3 RX (GPIO17)
- Module RX (pin 4) -> ESP32-S3 TX (GPIO18)
- Module GND (pin 2) -> ESP32-S3 GND
- Module VCC (pin 1) -> 5V source (NOT 3.3V!)

---

## 1. Most Common Reasons for "0 Bytes on ALL Baud Rates"

Ranked by probability:

1. **Wrong baud rate (~40% of cases)**
   - Factory default is 256000 baud
   - If someone previously sent a baud-rate-change command (0xA1), the sensor switched to another baud rate
   - You must try ALL baud rates: 9600, 19200, 38400, 57600, 115200, 230400, 256000, 460800
   - THIS IS THE #1 REASON FOR "BLANK AT ALL SPEEDS"

2. **TX/RX swapped (~25% of cases)**
   - Most common wiring error
   - Module TX must connect to ESP RX, and vice versa
   - "Visually confirmed" does not mean correct

3. **No/insufficient power (~15% of cases)**
   - LD2410C draws ~120mA during radar operation, peaks up to ~250mA
   - 3.3V supply will NOT work (needs 5V)
   - Weak USB port, long wires, or voltage drop can kill it

4. **Missing common ground (~10% of cases)**
   - ESP32 and sensor MUST share a GND reference
   - Without common ground, UART receiver never sees valid logic levels

5. **Module already changed baud rate (~5% of cases)**
   - A previous configuration session may have permanently changed the UART baud rate via command 0xA1

6. **Faulty module (~5% of cases)**
   - Manufacturing defect or damage from wrong wiring

7. **ESP32 UART not configured correctly (rare)**
   - Software UART may not work reliably at 256000 baud; use hardware UART

---

## 2. Power Check: Verify 5V Reaching LD2410C

### Visual checks:

**LED indicator:** The LD2410C has a built-in status LED on the PCB. When properly powered:
- Steady on (dim): normal operation, radar scanning
- Blinking: actively detecting movement/presence
- No light at all: no power OR module is dead
- Very dim/flickering: insufficient voltage or current

**Location:** The LED is near the center of the module PCB. Look for a small hole or translucent area near the radar chip.

### Multimeter test points:

**Step 1 - Measure at source:**
```
1. Set multimeter to DC voltage (20V range)
2. Red probe to 5V source output, black to source GND
3. Expected: 4.8V - 5.2V
```

**Step 2 - Measure at module pins:**
```
1. Set multimeter to DC voltage
2. Red probe to Module VCC pin (pin 1), black to Module GND pin (pin 2)
3. Expected: 4.8V - 5.2V (within 0.2V of source)
4. If <4.5V: voltage drop in wiring/connector
```

**Step 3 - Check common ground continuity:**
```
1. Set multimeter to continuity/resistance mode
2. Red probe to Module GND pin, black to ESP32-S3 GND pin
3. Expected: <1 ohm (continuous)
4. If open circuit: MISSING COMMON GROUND
```

**Step 4 - Check voltage drop on wiring:**
```
1. With power ON, measure voltage across each wire
2. VCC and GND wires should be ~0V drop
3. Any drop >0.2V indicates high resistance (bad connection, thin wire, cold solder joint)
```

### Power requirements summary:
- Voltage: 5V +/-0.2V (DO NOT use 3.3V)
- Current draw: ~120mA typical, up to ~250mA peak
- Must use a proper 5V source capable of >=300mA

---

## 3. TX/RX Swap Theory

### Why swapping TX/RX fixes things:

UART is full-duplex but each direction is separate:
- TX = Transmit = "This pin SENDS data OUT from this device"
- RX = Receive = "This pin RECEIVES data INTO this device"

When connecting two UART devices, you MUST cross them:
```
Device A TX --> Device B RX
Device A RX --> Device B TX
```

### The "from sensor perspective" confusion:

On the LD2410C module:
- TX label = "This pin sends data FROM the sensor" (sensor's perspective)
- RX label = "This pin receives data INTO the sensor" (sensor's perspective)

This is the standard convention. It means:
- Connect Module TX --> ESP32 RX (sensor's outgoing to ESP's incoming) CORRECT
- Connect Module RX --> ESP32 TX (ESP's outgoing to sensor's incoming) CORRECT

The labels ARE from the sensor's perspective, which is ALSO from the host's perspective for wiring purposes.

### Documented cases:

YES, there are many documented cases where TX/RX swap resolved the issue:
- ESPHome community reports frequently mention TX/RX swap as the #1 fix
- Common mistake: connecting Module TX to ESP TX (straight-through) which gives zero communication

### How to test swap theory:
```
Try swapping the TX/RX connections and test at 256000 baud.
If data appears after swap, TX/RX was wrong.
```

---

## 4. Voltage Level Concern: 3.3V ESP32-S3 vs 5V LD2410C

### The reality:

ESP32-S3 GPIOs are 3.3V logic and NOT 5V tolerant.

### Module TX to ESP32 RX direction (5V to 3.3V):
- This IS a concern. The LD2410C TX outputs 5V logic high.
- ESP32-S3 GPIOs are rated for 3.3V maximum input.
- 5V on a 3.3V GPIO can cause:
  - Unreliable readings
  - Long-term damage to the ESP32-S3 GPIO input protection diodes
  - In practice, many run this without immediate failure, but it is not guaranteed safe

### Module RX from ESP32 TX direction (3.3V to 5V):
- ESP32 TX sends 3.3V high to the module RX pin
- LD2410C RX pin is 5V logic, meaning its high threshold is approximately 0.7 x 5V = 3.5V
- 3.3V may NOT be recognized as a valid HIGH by the sensor
- This could cause the sensor to miss configuration commands

### Recommendation - simplest fix:

**Voltage divider on module TX line only:**
```
  Module TX (5V)
      |
     R1 = 10k ohm
      |
      +----> ESP32-S3 RX (GPIO17)
      |
     R2 = 20k ohm
      |
     GND

Result at ESP32 RX: 5V x 20/(10+20) = 3.33V CORRECT
```

### Can you run without a level shifter for debugging?

Short answer: Many users do, and it works "most of the time." But:
- You risk gradual ESP32 GPIO degradation
- RX (3.3V from ESP32) may not be recognized as HIGH by the 5V-tolerant sensor
- For a debug session, you can try without. For production, add the divider.

---

## 5. Quick "Is Sensor Alive?" Tests (No UART Needed)

### Test A: LED Observation
```
1. Power ON the sensor
2. Look at the PCB for the status LED
3. Expected behavior:
   - Steady dim light = module is powered and scanning
   - Blinking = actively detecting movement
   - No light = NOT powered or DEAD module
```

### Test B: OUT Pin Digital Output
```
The LD2410C has an OUT pin (pin 5) that goes HIGH when presence is detected.

1. Connect multimeter (DC voltage mode) to OUT pin and GND
2. Wait 10 seconds for the radar to initialize
3. Wave hand in front of the sensor
4. Expected: voltage switches between ~0V (no presence) and ~5V (presence detected)

If OUT pin responds to presence = module is ALIVE
If OUT pin stays at 0V = module may be dead or in wrong mode
```

**Note:** OUT pin behavior depends on the light_function setting. In default mode (light_function = off), the OUT pin may not reflect presence. Check with engineering mode enabled.

### Test C: Baud Rate Sweep with Terminal Program
```
Use any serial terminal (PuTTY, minicom, screen, Arduino Serial Monitor):

1. Connect: Module TX to UART adapter RX, Module RX to UART adapter TX
2. Select baud rate: 9600, send nothing, observe
3. Change to 19200, repeat
4. Continue through: 38400, 57600, 115200, 230400, 256000, 460800
5. At the CORRECT baud rate, you should see:
   - Continuous hex data stream (periodic target data frames)
   - Frame header: F4 F3 F2 F1
   - Frame footer: F8 F7 F6 F5

If you see nothing at ANY baud rate = sensor is likely DEAD
```

### Test D: Factory Reset Command
```
1. Connect at 256000 baud
2. Send the factory reset command:
   Frame: FD FC FB FA A2 04 03 02 01
   (Command 0xA2 = Reset to factory defaults)
3. Wait for ACK response
4. The sensor will reboot at 256000 baud
5. Reconnect at 256000 baud
```

---

## 6. USB-UART Adapter Direct Test

### Setup:
```
Hardware: CH340, CP2102, or FT232-based USB-UART adapter

Wiring (adapter to module):
  Adapter TX  --> Module RX (pin 4)
  Adapter RX  --> Module TX (pin 3)
  Adapter GND --> Module GND (pin 2)
  Module VCC  --> External 5V power (pin 1)
  NOTE: Do NOT power module from adapter's 5V pin unless adapter can supply 300mA+
```

### What to expect:

**At correct baud rate (256000):**
You will see a continuous stream of hex data frames appearing every ~100ms:

```
Frame type 1: Periodic target data
  Header: F4 F3 F2 F1 [data bytes] F8 F7 F6 F5
  Example: F4 F3 F2 F1 01 00 00 00 00 64 64 ... F8 F7 F6 F5

Frame type 2: ACK responses to commands
  Header: FD FC FB FA [command] [ack data] 04 03 02 01
```

**Key hex patterns to recognize:**
- Data frame header: F4 F3 F2 F1
- Data frame footer: F8 F7 F6 F5
- Command frame header: FD FC FB FA
- Command frame footer: 04 03 02 01

**If you see a continuous hex stream = sensor is ALIVE and communicating**
**If you see nothing at 256000 = try other baud rates (Section 5, Test C)**

### Software tools for USB-UART test:
```
Linux/macOS:
  screen /dev/ttyUSB0 256000
  minicom -b 256000 -D /dev/ttyUSB0

Windows:
  PuTTY: Serial, baud 256000, data 8, parity None, stop 1
  CoolTerm: Serial, 256000-8-N-1

Arduino IDE:
  Serial Monitor, baud 256000, "No line ending"
```

---

## 7. Complete 15-20 Minute Diagnostic Procedure

### Phase 1: Power Verification (3 minutes)
- [ ] Measure 5V at source (4.8-5.2V expected)
- [ ] Measure 5V at module VCC pin (4.8-5.2V expected)
- [ ] Check LED on module (should be steady or blinking)
- [ ] Verify common ground (continuity <1 ohm)
- [ ] Check voltage drop on wires (<0.2V drop)
- [ ] Test OUT pin with hand movement (~0V to ~5V switch expected)

**If Phase 1 fails:**
- LED off + no power at VCC pin = wiring/power source problem
- LED on but OUT pin stays 0V = module may be in wrong mode or dead
- Power OK but OUT pin not responding = sensor alive but needs UART config

### Phase 2: UART Connection Test (7 minutes)
- [ ] Verify wiring: Module TX to ESP RX (GPIO17), Module RX to ESP TX (GPIO18)
- [ ] Connect USB-UART adapter as standalone test (Section 6)
- [ ] At 256000 baud, look for hex data stream
- [ ] If no data, sweep all baud rates (Section 5, Test C)
- [ ] If found at different baud, send factory reset (0xA2 command)
- [ ] Try swapping TX/RX if still no data at any baud

**If Phase 2 succeeds:** sensor is alive, reconnect to ESP32-S3 at found baud

**If Phase 2 fails at ALL baud rates with USB-UART adapter:** sensor is likely DEAD

### Phase 3: ESP32-S3 Integration (5 minutes)
- [ ] Reconnect sensor to ESP32-S3 (Module TX to GPIO17 RX, Module RX to GPIO18 TX)
- [ ] Run diagnostic firmware at 256000 baud
- [ ] Monitor serial output for data
- [ ] If no data, try software UART at 256000 baud
- [ ] If still no data, try lower baud rates (115200, 9600)

### Phase 4: Voltage Level Fix (5 minutes if needed)
- [ ] If data works but ESP32 is unreliable, add voltage divider
- [ ] R1=10k from Module TX to ESP RX, R2=20k from ESP RX to GND
- [ ] Re-test communication

---

## Summary: Decision Tree

```
Module powered? (LED on, 5V at pin 1)
  NO  --> Fix power wiring
  YES --> OUT pin responds to hand?
    NO  --> Try baud rate sweep with USB-UART adapter
    YES --> Sensor alive but OUT pin in wrong mode
      --> Send factory reset or enable engineering mode

USB-UART adapter at 256000 baud shows hex stream?
  NO  --> Sweep all baud rates
    Found at different rate --> Send factory reset (0xA2)
    Found at 256000 but TX/RX wrong --> Swap TX/RX
    Nothing at ANY baud --> SENSOR IS DEAD

USB-UART adapter shows hex stream?
  YES --> Reconnect to ESP32-S3
    Data appears --> WORKING (add voltage divider for production)
```
