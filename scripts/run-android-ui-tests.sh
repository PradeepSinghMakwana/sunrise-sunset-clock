#!/usr/bin/env bash
# Run Android UI tests and collect diagnostics without losing Gradle's exit code.
# The NOAA calculation returns local civil time in the device zone. Configure it
# through AlarmManager (setprop is blocked on modern emulator builds), then verify
# the effective zone before launching instrumentation.
adb shell settings put global auto_time_zone 0
adb shell cmd alarm set-timezone America/Los_Angeles
device_timezone="$(adb shell date +%Z%z | tr -d '\r')"
if [[ "$device_timezone" != "PST-0800" && "$device_timezone" != "PDT-0700" ]]; then
    echo "Android 13 emulator timezone is '$device_timezone'; expected a California PST/PDT offset"
    exit 1
fi
adb shell am broadcast -a android.intent.action.TIMEZONE_CHANGED --es time-zone America/Los_Angeles >/dev/null 2>&1 || true

# Use a generic tall-phone display, not a Pixel hardware profile or OEM skin.
# Apply before launching the app so UI layout and screenshot evidence use it.
adb shell wm size 1080x2400
adb shell wm density 420
display_size="$(adb shell wm size | tr -d '\r')"
display_density="$(adb shell wm density | tr -d '\r')"
if [[ "$display_size" != *"Override size: 1080x2400"* ]]; then
    echo "Emulator display size was not applied: $display_size"
    exit 1
fi
if [[ "$display_density" != *"Override density: 420"* && "$display_density" != *"Physical density: 420"* ]]; then
    echo "Emulator density is neither overridden nor physically 420 dpi: $display_density"
    exit 1
fi

# Record the real Android 13 emulator display while UiAutomator performs
# the launcher/widget flow. This is device screen capture, not a rendered mock.
recording_device_path="/sdcard/sunrise-sunset-widget-demo.mp4"
recording_host_path="android-13-screenshots/sunrise-sunset-widget-demo.mp4"
recording_status=0
adb shell rm -f "$recording_device_path"
adb shell screenrecord --bit-rate 8000000 --time-limit 180 "$recording_device_path" >/tmp/sunrise-widget-screenrecord.log 2>&1 &
recording_client_pid=$!
sleep 2
if ! kill -0 "$recording_client_pid" 2>/dev/null; then
    echo "Android screenrecord failed to start"
    cat /tmp/sunrise-widget-screenrecord.log || true
    recording_status=1
fi

set +e
timeout --signal=TERM --kill-after=15s 300s gradle :app:connectedDebugAndroidTest
test_status=$?
if [[ "$test_status" -eq 124 || "$test_status" -eq 137 ]]; then
    echo "Instrumented test suite exceeded its 300-second suite deadline"
fi
set -e

# Ask Android screenrecord to finalize its MP4 container before pulling it.
adb shell 'recording_pid=$(pidof screenrecord); if [[ -n "$recording_pid" ]]; then kill -INT "$recording_pid"; fi' || true
wait "$recording_client_pid" || true

mkdir -p android-13-screenshots
if adb pull "$recording_device_path" "$recording_host_path"; then
    if [[ ! -s "$recording_host_path" ]]; then
        echo "Android screen recording was empty"
        recording_status=1
    else
        echo "Captured real Android emulator video: $recording_host_path"
        ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$recording_host_path" || true
    fi
else
    echo "Could not retrieve Android screen recording"
    recording_status=1
fi
# The Gradle connected-test task uninstalls the target app after instrumentation.
# Checkpoints are copied into shell-owned tmp during tests, so they survive cleanup.
adb pull /data/local/tmp/sunrise-sunset-ci/. android-13-screenshots/ || true
adb shell dumpsys appwidget > android-13-screenshots/appwidget-dump-after-test-cleanup.txt 2>&1 || true
adb logcat -d > android-13-screenshots/logcat.txt 2>&1 || true
adb exec-out screencap -p > android-13-screenshots/emulator-final.png 2>/dev/null || true

# Evidence completeness is part of this job: screenshots without their UI
# hierarchies are not sufficient to diagnose Launcher3 picker failures.
required_screenshots=(
    "01-app-setup.png"
    "02-launcher-before.png"
    "02-home-screen-widget.png"
    "04-app-setup-ready.png"
    "05-launcher-edit-menu.png"
    "06-widget-picker-open.png"
    "07-widget-row-selected.png"
    "08-widget-after-placement.png"
)
required_hierarchies=(
    "01-app-setup.xml"
    "02-launcher-before.xml"
    "02-home-screen-widget.xml"
    "04-app-setup-ready.xml"
    "05-launcher-edit-menu.xml"
    "06-widget-picker-open.xml"
    "07-widget-row-selected.xml"
    "08-widget-after-placement.xml"
)
evidence_status=0
for file in "${required_screenshots[@]}"; do
    if [[ ! -s "android-13-screenshots/$file" ]]; then
        echo "Missing or empty Android 13 screenshot: $file"
        evidence_status=1
    fi
done
for file in "${required_hierarchies[@]}"; do
    if [[ ! -s "android-13-screenshots/$file" ]]; then
        echo "Missing or empty Android 13 UI hierarchy: $file"
        evidence_status=1
    fi
done
if [[ "$test_status" -eq 0 && "$evidence_status" -ne 0 ]]; then
    test_status=1
fi

if [[ "$test_status" -eq 0 && "$recording_status" -ne 0 ]]; then
    test_status=1
fi

exit "$test_status"
