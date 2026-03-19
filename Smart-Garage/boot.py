from machine import Pin,PWM, SoftI2C
import time
import ssd1306
from umqtt import MQTTClient
import buzzer
import network
import ujson
import _thread

try:
    from config import NAME_AP, PASSWORD_AP
except ImportError:
    raise RuntimeError("Missing config.py! Copy config.py.example to config.py and fill in your WiFi credentials.")

BAR_CLOSED_DUTY = 75
BAR_OPENED_DUTY = 128
red_led = Pin(15, Pin.OUT)
yellow_led = Pin(14, Pin.OUT)
green_led = Pin(13, Pin.OUT)
sg90 = PWM(Pin(22, mode=Pin.OUT))
sg90.freq(50)
i2c = SoftI2C(scl=Pin(16), sda=Pin(17))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)
infrared_sensor = Pin(5, Pin.IN)
buz = buzzer.BUZZER(18)
alarm = False
actual_duty = BAR_CLOSED_DUTY
opened_by_car = False
infrared_on = False

def show_text(text: str):
    oled.fill(0)
    oled.show()
    text_width = len(text) * 8
    text_height = 8
    x = (oled.width - text_width) // 2
    y = (oled.height - text_height) // 2
    oled.text(text, x, y)
    oled.show()

def reset():
    red_led.off()
    yellow_led.off()
    green_led.off()
    sg90.duty(BAR_CLOSED_DUTY)

def toggle(led):
    led.value(not led.value())

def open_garage():
    global actual_duty, opened_by_car
    if actual_duty == BAR_OPENED_DUTY - 1:
        return
    opened_by_car = True
    red_led.off()
    show_text("APERTURA...")
    for duty in range(BAR_CLOSED_DUTY, BAR_OPENED_DUTY):
        toggle(yellow_led)
        sg90.duty(duty)
        time.sleep(0.1)
    actual_duty = sg90.duty()
    yellow_led.off()
    show_text("LIBERO")
    green_led.on()
    return

def close_garage(text: str):
    global actual_duty, opened_by_car, infrared_on
    if actual_duty == BAR_CLOSED_DUTY:
        return
    opened_by_car = False
    infrared_on = False
    green_led.off()
    red_led.off()
    show_text("CHIUSURA...")
    for duty in reversed(range(BAR_CLOSED_DUTY, actual_duty)):
        toggle(yellow_led)
        sg90.duty(duty)
        time.sleep(0.1)
    actual_duty = sg90.duty()
    yellow_led.off()
    show_text(text)
    red_led.on()
    return

def close_garage_with_infrared(text: str):
    global actual_duty, opened_by_car, infrared_on, alarm
    opened_by_car = False
    green_led.off()
    red_led.off()
    show_text("CHIUSURA...")
    for duty in reversed(range(BAR_CLOSED_DUTY, actual_duty)):
        toggle(yellow_led)
        sg90.duty(duty)
        time.sleep(0.1)
    actual_duty = sg90.duty()
    yellow_led.off()
    show_text(text)
    red_led.on()
    return

def set_garage():
    global actual_duty
    reset()
    show_text("LIBERO")
    red_led.on()

def open_garage_in_danger():
    global alarm, actual_duty, client
    leds = [red_led, yellow_led, green_led]
    opened = False
    red_led.off()
    yellow_led.off()
    green_led.off()
    count = 0
    show_text("ALLARME!")
    while alarm:
        for duty in range(BAR_CLOSED_DUTY, BAR_OPENED_DUTY):
            if count == 3:
                count = 0
            if alarm:
                toggle(leds[count])
            if not opened:
                sg90.duty(duty)
                actual_duty = duty
            time.sleep(0.1)
            count += 1
        opened = True
    return

###### Callback function
def subCallback(topic, msg):
    global alarm

    if msg == b'Open':
        if alarm:
            return
        print(msg)
        open_garage()
    elif msg == b'Close':
        if alarm:
            return
        print(msg)
        close_garage("LIBERO")
    elif msg == b'Stop':
        print(msg)
        alarm = False
        close_garage("LIBERO")
    return

##### Main

topic = "Parking19/test"
client_id = 'salvo'

sta_if = network.WLAN(network.STA_IF)
if not sta_if.isconnected():
    print('Connection...')
    sta_if.active(True)
    sta_if.connect(NAME_AP, PASSWORD_AP)
    while not sta_if.isconnected():
        pass
print('Successfully connected!')
print('Network settings:', sta_if.ifconfig())


print("Starting smart garage...")
set_garage()

try:
    client = MQTTClient(client_id, "test.mosquitto.org")
    client.set_callback(subCallback)
    client.connect()
    client.subscribe(topic)
    while True:
        client.check_msg()
        if infrared_on:
            pass
        elif infrared_sensor.value() == 0 and opened_by_car:
            infrared_on = True
            close_garage_with_infrared("OCCUPATO")
        elif infrared_sensor.value() == 0 and not opened_by_car:
            alarm = True
        if alarm:
            _thread.start_new_thread(open_garage_in_danger, ())
        while alarm:
            for note in buzzer.alarm:
                client.check_msg()
                if not alarm:
                    break
                if note != 0:
                    buz.pwm.duty(512)
                    buz.pwm.freq(note)
                time.sleep_ms(150)
                buz.pwm.duty(0)
except Exception as e:
    print('exception: ', e)
finally:
    reset()
    client.disconnect()
