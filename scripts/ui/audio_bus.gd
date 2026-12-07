extends Node
## Global audio: the looping court theme and the single mute switch that both
## the music bed and every pooled SFX player read.

const TRACK := "res://assets/audio/music_court.wav"
const MUSIC_DB := -9.0
const MUTED_DB := -60.0

var enabled := true
var _player: AudioStreamPlayer
var _tween: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_player = AudioStreamPlayer.new()
	_player.bus = "Master"
	_player.volume_db = MUTED_DB
	add_child(_player)

	var stream = load(TRACK)
	if stream == null:
		return
	# the import declares the loop; make sure it is a whole-track forward loop
	if stream is AudioStreamWAV:
		var secs: float = stream.get_length()
		if secs > 0.5:
			stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
			stream.loop_begin = 0
			stream.loop_end = int(secs * stream.mix_rate)
	_player.stream = stream
	_player.play()
	_fade(MUSIC_DB, 3.5)


func set_enabled(value: bool) -> void:
	if enabled == value:
		return
	enabled = value
	if enabled:
		if not _player.playing:
			_player.play()
		_fade(MUSIC_DB, 0.9)
	else:
		_fade(MUTED_DB, 0.6)


func _fade(db: float, secs: float) -> void:
	if _tween and _tween.is_valid():
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_player, "volume_db", db, secs)
