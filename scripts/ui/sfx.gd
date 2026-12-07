extends Node
class_name Sfx
## Small pooled SFX player. Missing files are skipped, never fatal.

const NAMES := ["move", "capture", "select", "ui", "check", "promote", "win", "lose", "start"]

var _streams := {}
var _players: Array[AudioStreamPlayer] = []
var _next := 0


## The global mute lives on the AudioBus autoload; look it up by path so this
## script never depends on the autoload identifier being registered first.
var enabled: bool:
	get:
		var bus := _bus()
		return true if bus == null else bus.enabled
	set(value):
		var bus := _bus()
		if bus:
			bus.set_enabled(value)


func _bus() -> Node:
	return get_node_or_null("/root/AudioBus") if is_inside_tree() else null


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in NAMES:
		var path := "res://assets/audio/sfx/%s.wav" % n
		if ResourceLoader.exists(path):
			_streams[n] = load(path)
	for i in 8:
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_players.append(p)


func play(name: String, volume_db: float = -6.0, pitch: float = 1.0) -> void:
	if not enabled or not _streams.has(name):
		return
	var p := _players[_next]
	_next = (_next + 1) % _players.size()
	p.stream = _streams[name]
	p.volume_db = volume_db
	p.pitch_scale = pitch
	p.play()
