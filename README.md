# MQTT Random Number Collector

## Project overview

A publisher on the teacher's VM sends a random integer from 1 to 100 every two minutes. Mosquitto receives the messages on `test/aleks/random`. A Python collector subscribes to that topic and inserts each number into MySQL with a receipt timestamp.

## Prerequisites and VM setup

Create an Ubuntu VM in VirtualBox on the classroom PC. Install Docker Engine and Docker Compose. Use a bridged network adapter so the teacher's VM can reach the Ubuntu VM. On Ubuntu, run `ip route get 10.152.33.194` and use the IP shown after `src` as the broker address.

## Docker and database setup

On a fresh Ubuntu setup, run the following from the project directory. Wait for MySQL to finish starting before running the SQL commands.

```bash
collector_password=$(openssl rand -hex 16)
(umask 077; printf 'COLLECTOR_DB_PASSWORD=%s\n' "$collector_password" > .env)
sudo docker compose up -d mosquitto database-server
```

```bash
sudo docker compose exec -T database-server \
  sh -c 'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' \
  < db-init/01-random-numbers.sql

sudo docker compose exec -T database-server \
  sh -c 'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' <<SQL
CREATE USER IF NOT EXISTS 'mqtt_collector'@'%' IDENTIFIED BY '$collector_password';
ALTER USER 'mqtt_collector'@'%' IDENTIFIED BY '$collector_password';
GRANT INSERT ON mydb.random_numbers TO 'mqtt_collector'@'%';
SQL

unset collector_password
sudo docker compose up -d --build collector
```

The `random_numbers` table stores a row ID, receipt timestamp, and number. The `database-files` volume preserves the rows across restarts.

## MQTT and remote publisher

Mosquitto uses `mosquitto/config/mosquitto.conf` and listens on TCP port `1883`. From the teacher's VM, check that `nc -vz -w 3 UBUNTU_IP 1883` succeeds, replacing `UBUNTU_IP` with your Ubuntu VM's address.

Copy `publish-random.sh` into your assigned folder under `~/test/` on the teacher's VM. Set the script's `-h` address to your Ubuntu VM's IP. From that folder, start one copy:

```bash
chmod +x publish-random.sh
nohup ./publish-random.sh > publish-random.log 2>&1 < /dev/null &
echo "$!" > publish-random.pid
```

To stop the publisher, check that the PID saved in `publish-random.pid` belongs to your script and run `kill PID` with that number. To stop the containers on Ubuntu, run `sudo docker compose stop`.

## Verification

Run `sudo docker compose ps` to check the services and `sudo docker compose logs collector` to see the stored values.

On Ubuntu, use this command to observe MQTT messages with timestamps:

```bash
sudo docker exec -it mosquitto mosquitto_sub \
  -h 127.0.0.1 -t 'test/aleks/random' -F '%I %t %p'
```

Check the database:

```bash
sudo docker compose exec -T database-server sh -c \
  'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE" -e "SELECT id, received_at, number_value FROM random_numbers ORDER BY id DESC LIMIT 5;"'
```

Restart MySQL with `sudo docker compose restart database-server` and repeat the query. In my test, values `51` and `100` were stored about two minutes apart, and both rows survived the restart.

## Troubleshooting

- If Mosquitto restarts, check `sudo docker compose logs mosquitto` and verify the config mount points to `mosquitto/config`.
- If the publisher cannot connect, check the Ubuntu VM's IP and test port `1883` from the teacher's VM.
- If the collector reports a MySQL error, check that the table and account were created and that the password matches `COLLECTOR_DB_PASSWORD` in `.env`.
