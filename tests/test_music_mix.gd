extends SceneTree
## Measures the real mix: the theme must be audible on the Master bus, and the
## mute switch must silence it. Needs an audio device, so run it windowed:
##   godot --path . --script res://tests/test_music_mix.gd

var fails := 0
var cap: AudioEffectCapture


func check(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
		print("FAIL ", label)
	else:
		print("ok   ", label)


func _init() -> void:
	call_deferred("_go")


func _peak_db(secs: float) -> float:
	cap.clear_buffer()
	var peak := 0.0
	var until := Time.get_ticks_msec() + int(secs * 1000.0)
	while Time.get_ticks_msec() < until:
		await create_timer(0.05).timeout
		for f in cap.get_buffer(8192):
			peak = maxf(peak, maxf(absf(f.x), absf(f.y)))
	if peak <= 0.0:
		return -100.0
	return linear_to_db(peak)


func _go() -> void:
	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	await create_timer(1.0).timeout

	cap = AudioEffectCapture.new()
	cap.buffer_length = 2.0
	AudioServer.add_bus_effect(0, cap)
	AudioServer.set_bus_effect_enabled(0, AudioServer.get_bus_effect_count(0) - 1, true)

	await create_timer(3.0).timeout           # the theme fades in over 3.5 s
	var loud: float = await _peak_db(1.5)
	print("music peak %.1f dB" % loud)
	check(loud > -40.0, "theme is audible on the master bus")
	check(loud < -2.0, "theme is not clipping")

	var bus = root.get_node_or_null("AudioBus")
	bus.set_enabled(false)
	await create_timer(1.0).timeout
	var muted: float = await _peak_db(1.5)
	print("muted peak %.1f dB" % muted)
	check(muted < -45.0, "mute silences the theme")

	bus.set_enabled(true)
	await create_timer(1.2).timeout
	var again: float = await _peak_db(1.5)
	print("resumed peak %.1f dB" % again)
	check(again > -40.0, "unmute brings the theme back")

	print("MUSIC: %s (%d failures)" % ["PASS" if fails == 0 else "FAIL", fails])
	quit()
