import os

import mysql.connector
import paho.mqtt.client as mqtt


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe("test/aleks/random", qos=1)


def on_message(client, userdata, message):
    try:
        number = int(message.payload)
    except ValueError:
        client.ack(message.mid, message.qos)
        return

    if 1 <= number <= 100:
        with mysql.connector.connect(
            host="database-server",
            user="mqtt_collector",
            password=os.environ["COLLECTOR_DB_PASSWORD"],
            database="mydb",
            autocommit=True,
            connection_timeout=5,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO random_numbers (number_value) VALUES (%s)",
                    (number,),
                )
        print(f"Stored {number}")

    client.ack(message.mid, message.qos)


client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="aleks-mysql-collector",
    clean_session=False,
    manual_ack=True,
)
client.on_connect = on_connect
client.on_message = on_message
client.connect_async("mosquitto", 1883)
client.loop_forever(retry_first_connection=True)
