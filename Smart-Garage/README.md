# Smart Garage

IoT smart garage system built with MicroPython on ESP32.

## Features

- **Automatic barrier** controlled by a servo motor (SG90)
- **Traffic light LEDs** (red/yellow/green) indicating garage status
- **OLED display** (SSD1306) showing real-time status messages
- **Infrared sensor** for vehicle detection
- **Buzzer alarm** triggered on unauthorized access
- **MQTT remote control** (open/close/stop commands via `test.mosquitto.org`)

## Hardware

| Component | GPIO Pin |
|-----------|----------|
| Red LED | 15 |
| Yellow LED | 14 |
| Green LED | 13 |
| Servo SG90 | 22 |
| OLED SCL | 16 |
| OLED SDA | 17 |
| IR Sensor | 5 |
| Buzzer | 18 |

## Setup

1. Copy `config.py.example` to `config.py` and fill in your WiFi credentials:
   ```python
   NAME_AP = 'YOUR_WIFI_SSID'
   PASSWORD_AP = 'YOUR_WIFI_PASSWORD'
   ```

2. Flash MicroPython on your ESP32

3. Upload all `.py` files to the board

## MQTT Commands

Publish to topic `Parking19/test`:
- `Open` - open the garage barrier
- `Close` - close the garage barrier
- `Stop` - stop the alarm and close the barrier

## Files

- `boot.py` - main application logic
- `buzzer.py` - buzzer driver and musical notes definitions
- `servo.py` - servo motor driver class (TowerPro SG90)
- `config.py` - WiFi credentials (not tracked by git)
