extends Node2D
## Boot scene: backdrop, title menu, and the match.

const STAGE := Vector2(960, 540)

var stage: Node2D
var backdrop: ColorRect
var menu: Control
var game: Game
var menu_sfx: Sfx
var mode := "ai"
var level := 2
var diff_buttons: Array[Button] = []
var sound_label: PixelLabel
var logo_sprite: Sprite2D
var play_dim: ColorRect
var play_glow: Sprite2D


func _ready() -> void:
	backdrop = ColorRect.new()
	backdrop.color = Color("#0a0710")
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(backdrop)

	stage = Node2D.new()
	add_child(stage)

	_build_background()
	_build_ambient()

	menu_sfx = Sfx.new()
	add_child(menu_sfx)

	menu = Control.new()
	menu.size = STAGE
	menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage.add_child(menu)
	_build_menu()

	get_viewport().size_changed.connect(_layout)
	_layout()


func _layout() -> void:
	var vs: Vector2 = get_viewport().get_visible_rect().size
	backdrop.size = vs
	stage.position = ((vs - STAGE) * 0.5).floor()


func _build_background() -> void:
	if ResourceLoader.exists("res://assets/board/bg_room.png"):
		var bg := Sprite2D.new()
		bg.texture = load("res://assets/board/bg_room.png")
		bg.centered = false
		stage.add_child(bg)
	else:
		var fill := ColorRect.new()
		fill.color = Color("#151020")
		fill.size = STAGE
		fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
		stage.add_child(fill)
		for i in 12:
			var band := ColorRect.new()
			band.color = Color(0.09 + i * 0.004, 0.07 + i * 0.003, 0.12 + i * 0.005, 1)
			band.position = Vector2(0, i * 45)
			band.size = Vector2(960, 46)
			band.mouse_filter = Control.MOUSE_FILTER_IGNORE
			stage.add_child(band)

	if ResourceLoader.exists("res://assets/board/vignette.png"):
		var v := Sprite2D.new()
		v.texture = load("res://assets/board/vignette.png")
		v.centered = false
		stage.add_child(v)


func _build_ambient() -> void:
	var p := CPUParticles2D.new()
	p.position = Vector2(480, 300)
	p.amount = 42
	p.lifetime = 9.0
	p.preprocess = 4.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(470, 250)
	p.direction = Vector2(0, -1)
	p.spread = 35.0
	p.gravity = Vector2(0, -2.5)
	p.initial_velocity_min = 1.0
	p.initial_velocity_max = 7.0
	p.scale_amount_min = 0.25
	p.scale_amount_max = 0.7
	p.color = Color(1.0, 0.82, 0.5, 0.22)
	if ResourceLoader.exists("res://assets/ui/fx/fx_glow.png"):
		p.texture = load("res://assets/ui/fx/fx_glow.png")
	p.z_index = 5
	stage.add_child(p)


func _build_menu() -> void:
	var dim := ColorRect.new()
	dim.color = Color(0.03, 0.02, 0.05, 0.42)
	dim.size = STAGE
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	menu.add_child(dim)

	if ResourceLoader.exists("res://assets/ui/logo.png"):
		logo_sprite = Sprite2D.new()
		logo_sprite.texture = load("res://assets/ui/logo.png")
		logo_sprite.centered = false
		logo_sprite.position = Vector2(240, 42)
		menu.add_child(logo_sprite)
	else:
		var title := UiKit.label("GAMBIT", 8, UiKit.GOLD, 1, 960)
		title.position = Vector2(0, 70)
		menu.add_child(title)

	var sub := UiKit.label("A DUEL OF CROWNS", 2, UiKit.MUTED, 1, 960)
	sub.position = Vector2(0, 218)
	menu.add_child(sub)

	var primary := UiKit.button("PLAY THE COURT", Vector2(320, 48), _play_ai, 2)
	primary.position = Vector2(320, 258)
	menu.add_child(primary)

	var local := UiKit.button("TWO PLAYERS", Vector2(320, 44), _play_local, 2)
	local.position = Vector2(320, 318)
	menu.add_child(local)

	var dlabel := UiKit.label("COURT STRENGTH", 1, UiKit.MUTED, 1, 960)
	dlabel.position = Vector2(0, 380)
	menu.add_child(dlabel)

	var names := ["SQUIRE", "KNIGHT", "WARLORD"]
	for i in 3:
		var b := UiKit.button(names[i], Vector2(140, 38), _set_level.bind(i + 1), 1)
		b.position = Vector2(258 + i * 152, 396)
		menu.add_child(b)
		diff_buttons.append(b)

	var foot := UiKit.label("GAMBIT · IVORY ORDER VS OBSIDIAN COURT", 1, UiKit.MUTED, 1, 960)
	foot.position = Vector2(0, 496)
	menu.add_child(foot)

	var sbtn := UiKit.button("SOUND: ON", Vector2(110, 26), _toggle_sound, 1)
	sbtn.position = Vector2(16, 12)
	menu.add_child(sbtn)
	sound_label = sbtn.get_child(0)

	_refresh_difficulty()


func _refresh_difficulty() -> void:
	var base := ["SQUIRE", "KNIGHT", "WARLORD"]
	for i in diff_buttons.size():
		diff_buttons[i].modulate = Color.WHITE if level == i + 1 else Color(0.62, 0.58, 0.66)
		var l := diff_buttons[i].get_child(0)
		if l is PixelLabel:
			l.text = "[ %s ]" % base[i] if level == i + 1 else base[i]


func _set_level(n: int) -> void:
	level = n
	menu_sfx.play("ui")
	_refresh_difficulty()


func _play_ai() -> void:
	_start_game("ai")


func _play_local() -> void:
	_start_game("local")


func _toggle_sound() -> void:
	menu_sfx.enabled = not menu_sfx.enabled
	menu_sfx.play("ui")
	sound_label.text = "SOUND: ON" if menu_sfx.enabled else "SOUND: OFF"


func _start_game(p_mode: String) -> void:
	mode = p_mode
	menu_sfx.play("start", -4)
	menu.visible = false
	_set_play_lighting(true)
	game = Game.new()
	game.mode = mode
	game.level = level
	game.exit_to_menu.connect(_exit_game)
	stage.add_child(game)
	game.sfx.enabled = menu_sfx.enabled


## Push the hall back and pool warm light under the board while a match runs.
func _set_play_lighting(on: bool) -> void:
	if play_dim == null:
		play_dim = ColorRect.new()
		play_dim.color = Color(0.02, 0.012, 0.035, 0.46)
		play_dim.size = STAGE
		play_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
		stage.add_child(play_dim)
		play_glow = Sprite2D.new()
		if ResourceLoader.exists("res://assets/ui/fx/fx_glow.png"):
			play_glow.texture = load("res://assets/ui/fx/fx_glow.png")
		play_glow.centered = true
		play_glow.position = Vector2(320, 258)
		play_glow.scale = Vector2(8.6, 5.2)
		play_glow.modulate = Color(1.0, 0.7, 0.4, 0.17)
		play_glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		stage.add_child(play_glow)
	play_dim.visible = on
	play_glow.visible = on


func _exit_game() -> void:
	if game:
		game.queue_free()
		game = null
	_set_play_lighting(false)
	menu.visible = true
	menu_sfx.play("ui")


func _unhandled_input(event: InputEvent) -> void:
	if game == null:
		if event.is_action_pressed("ui_accept"):
			_play_ai()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if game:
			game.handle_back()
		else:
			get_tree().quit()
