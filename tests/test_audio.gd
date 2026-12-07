extends SceneTree
## Checks the audio bus boots, loops the theme and honours the global mute.
## Run: godot --headless --path . --script res://tests/test_audio.gd

var fails := 0


func check(cond: bool, label: String) -> void:
	if not cond:
		fails += 1
		print("FAIL ", label)
	else:
		print("ok   ", label)


func _init() -> void:
	call_deferred("_go")


func _go() -> void:
	await process_frame
	var bus = root.get_node_or_null("AudioBus")
	check(bus != null, "audio bus autoload exists")
	if bus == null:
		print("AUDIO: FAIL")
		quit()
		return

	var stream = load("res://assets/audio/music_court.wav")
	check(stream is AudioStreamWAV, "theme imports as AudioStreamWAV")
	if stream is AudioStreamWAV:
		var secs: float = stream.get_length()
		check(stream.loop_mode == AudioStreamWAV.LOOP_FORWARD, "theme loops forward")
		check(secs > 70.0 and secs < 95.0, "theme is about 80 seconds (%.1f)" % secs)

	check(bus.get_child_count() > 0, "music player exists")
	var player: AudioStreamPlayer = bus.get_child(0)
	check(player.stream == stream, "music player holds the theme")
	check(player.playing, "music starts playing")

	var sfx = Sfx.new()
	root.add_child(sfx)
	check(sfx.enabled, "sfx starts unmuted")
	sfx.enabled = false
	check(bus.enabled == false, "sfx mute reaches the bus")
	sfx.enabled = true
	check(bus.enabled, "unmute reaches the bus")

	# a missing name must not crash the pool
	sfx.play("does_not_exist")
	check(true, "unknown sfx name is ignored")

	await create_timer(0.2).timeout
	print("AUDIO: %s (%d failures)" % ["PASS" if fails == 0 else "FAIL", fails])
	quit()
