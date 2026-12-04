A source for my ESPHome configs

NOTE: I'm on macOS and use orbstack to get around docker desktops poor handling on `--network host`. I also installed the `mac_mdns_dns.py` script to proxy dns queries around; this makes lookups for .localdomain and .local work instantly in the container. The script runs on my mac via:

```bash
# first install
sudo launchctl bootstrap system /Library/LaunchDaemons/com.local.mdns-dns-proxy.plist

# restart
sudo launchctl kickstart -k system/com.local.mdns-dns-proxy

# logs
tail -f /tmp/mdns-dns-proxy.log

# remove
sudo launchctl bootout system /Library/LaunchDaemons/com.local.mdns-dns-proxy.plist

```

The day-to-day operations of the containers would be: 

```bash
# only once, really
docker context use orbstack

# as needed to keep up to date
docker pull ghcr.io/esphome/esphome

# the general command with a sprinkle of DNS setting to use the redirector
docker run --name esphome --rm --network host \
       -v "${PWD}"/device-yamls:/config \
       -v "${PWD}"/solark:/solark \
       -v "${PWD}"/n60:/n60 \
       --dns $(ifconfig bridge100 | awk '/inet /{print $2}') \
       -it ghcr.io/esphome/esphome
       
```

In another terminal, for python/etc operations:

```bash
docker exec -ti esphome bash
```

Generate key/pass like this:
```bash
openssl rand -base64 32 && \
openssl rand -hex 16
```
