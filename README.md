# Samsung TV for eisy

![Samsung TV](samsung-tv.png)

See whether each Samsung TV in your home is on, and let your programs control the newer ones: power, volume, mute, source, HDMI and home. It works over your own network, with no Samsung account or SmartThings. Direct alerts to UD Mobile and by voice on Alexa, with no program to write (voice needs the Alexa Devices plugin).

- Not all TVs support all features.
- Name each TV it finds, then press Allow on the TV once.
- TVs made before 2016 show On or Off only, and turning on needs a TV that can wake over the network.
- Alerts when a TV's software version changes, its remote control becomes Not Allowed, or it has not been seen for 3 days. An optional daily report gives each TV's status.
- Many Samsung TVs report no software version; for those there is no version alert.
- Step-by-step setup: below
- Alexa Devices: https://github.com/macjeff/alexa-devices-eisy

7-day free trial.

FULLY COMPATIBLE WITH NEW EISY PLUGINS.

**Not all TVs support all features.**

## Set up each TV

1. Turn the TV on. A TV that is off is not found.
2. Wait about a minute, or press Discover. On the Configuration page type your name for each TV found and save.
3. At the TV, press **Connect** on its node, then choose **Allow** on the TV within about 40 seconds. Each TV asks only once.

If no box appears: on the TV open Settings, General, External Device Manager, Device Connection Manager, set Access Notification to First Time Only, remove this system from Device List if it was denied, and press Connect again.

For Turn On: turn on Power On with Mobile (Settings, General, Network, Expert Settings). Not every TV can be turned on over the network.

## What you see

- **Status**: On or Off. A TV that does not answer twice in a row counts as Off.
- **Remote Control**: Not Yet, Press Allow On TV, Allowed or Not Allowed.

## Buttons

Connect, Turn On, Turn Off, Volume Up, Volume Down, Mute or Unmute, Source Menu, HDMI Input 1 to 4 (not all TVs accept it), Home Screen. There is no volume number: the TV does not report it. Older TVs have no buttons.

## Phone alerts (UD Mobile)

Supports direct UD Mobile alerts, with no program to write: a TV whose software version changed, a TV whose Remote Control became Not Allowed, and a TV not seen for 3 days. Off until you turn them on.

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. In this plugin's Configuration, add a custom parameter named `phone_alerts` with the value `yes`, and Save.
3. Optional: to alert one UD Mobile group only, add `alert_group` with the group's name exactly as UD Mobile shows it.
4. Optional: add `alert_skip` with the alerts you do not want, separated by commas: version updated, remote control, not seen.
5. Reload the eisy page, open the Samsung TV controller node and press **Send Test Alert**.

## Alexa alerts

Supports Alexa alerts (requires the Alexa Devices plugin): your Echo or speaker group says the same alerts. Off until you turn them on.

1. Install **Alexa Devices**, version 2.2 or newer (2.1 works with Echo numbers only), from the eisy plugin store, and sign it in to Amazon. Page: https://github.com/macjeff/alexa-devices-eisy Forum: https://forum.universal-devices.com/topic/47873-alexa-devices-21-speaks-for-other-plugins/
2. In this plugin's Configuration, add `alexa_alerts` with the value `yes`, and Save.
3. Choose the Echo (optional): see **Pick which Echo speaks** below. Leave `alexa_device` empty and every Echo speaks.
4. Optional: `alexa_message` for your own wording, with {what} where the alert goes. Start it with `[announce]` for a chime.
5. Press **Send Test Alert**. The Echo says it within a few seconds.

- **alexa_device**: which Echo or speaker group speaks. Leave it empty and every Echo speaks. To use one, type its **name** (for example `Kitchen`) or its **number** (for example `5`). Capitals, spaces and apostrophes do not matter: `Jeffs office` finds Jeff's office. Names need Alexa Devices 2.2 or newer. See "Pick which Echo speaks" below for how to find the name and the number.

### Pick which Echo speaks

By default every Echo speaks. To use just one:

1. In eisy-ui, open the **Alexa Devices** plugin and click its **Announcements** node.
2. Press **Set Target**. The list shows every Echo and speaker group with its number, like **Kitchen (5)** or **Jeffs office (11)**. Do not choose one; just read it and close the list.
3. Open this plugin's **Configuration** page, add the setting **alexa_device**, and type the name (`Kitchen`) or the number (`5`). Press **Save**.
4. Press **Send Test Alert** on this plugin's controller node and listen. The Echo you picked should speak.

Good to know:
- A name or a number both work. Names are easier to read; numbers are shorter.
- If two Echos have similar names, type the whole name. A name that fits two Echos is refused, and the log says so.
- If the name matches no Echo, nothing is spoken and the log says "no Echo called ...". Check the spelling against the Set Target list.
- Speaker groups work too, so one group can reach many Echos.
- If you ever delete and reinstall Alexa Devices, names keep working, but numbers might change. Check the Set Target list again.
- To pick the Echo for one message only, start `alexa_message` with `[device Kitchen]` or `[device 5]`. Start it with `[announce]` for the announcement chime. You can use both: `[device Kitchen] [announce] Heads up. {what}`.

`alert_skip` applies to both. Alerts are checked once a minute, starting a few minutes after the plugin starts. They are extra notice only.

## Daily report

For one message a day with each TV's status and software version, add the setting `report_time` with a time such as `7:00 AM` or `07:00`, and Save. It goes to UD Mobile if `phone_alerts` is yes and is spoken if `alexa_alerts` is yes. Optional: `report_group` sends it to another UD Mobile group than `alert_group`. Without `report_time` there is no report. To try it now, press **Send Test Alert** on the controller node; it sends the report too. If the plugin was not running at that time, the report waits for the next day.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears. Alexa speaks on the Echo or speaker group set in `alexa_device` (empty or 0 is All Devices) and needs the Alexa Devices plugin.

## Software version

When a TV reports a real software version, its node shows **Software Version** and you get an alert when it changes. Many Samsung TVs report "Unknown" to the network; then nothing is shown and no version alert can be sent. The plugin cannot tell whether an update is waiting.

## IP addresses

No reservation is needed. TVs are recognized by their own ID and their address is updated when they are found again. While a TV is off the last address seen is used.

Samsung and SmartThings are trademarks of Samsung. This plugin is not made or approved by Samsung.
