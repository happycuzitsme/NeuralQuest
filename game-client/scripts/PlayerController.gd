extends CharacterBody2D

# PlayerController handles 2D movement and interaction triggers in the Campus World.

@export var speed: float = 250.0
@export var acceleration: float = 1500.0
@export var friction: float = 2000.0

var active_terminal = null

func _physics_process(delta: float) -> void:
	# Get input direction vector (handles WASD / Arrow keys out of the box in Godot)
	var input_vector = Vector2.ZERO
	input_vector.x = Input.get_action_strength("ui_right") - Input.get_action_strength("ui_left")
	input_vector.y = Input.get_action_strength("ui_down") - Input.get_action_strength("ui_up")
	input_vector = input_vector.normalized()
	
	if input_vector != Vector2.ZERO:
		# Accelerate towards max speed
		velocity = velocity.move_toward(input_vector * speed, acceleration * delta)
	else:
		# Apply friction to slow down smoothly
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		
	move_and_slide()

func _unhandled_input(event: InputEvent) -> void:
	# Check for interaction input (Spacebar / Enter by default in ui_accept, or 'E')
	if event.is_action_pressed("ui_accept") or event.is_action_pressed("interact"):
		if active_terminal != null:
			_interact_with_terminal()

func _interact_with_terminal() -> void:
	if active_terminal.has_method("open_interface"):
		active_terminal.open_interface()
	else:
		push_warning("PlayerController: Detected terminal node lacks 'open_interface()' method.")

# Signal receivers to hook up to Area2D collision zones
func _on_interaction_area_entered(area: Area2D) -> void:
	if area.is_in_group("quiz_terminals"):
		active_terminal = area
		# Display an interaction prompt on UI if available
		print("Press Space/Enter to interact with: " + area.name)

func _on_interaction_area_exited(area: Area2D) -> void:
	if area == active_terminal:
		active_terminal = null
		print("Player walked away from the terminal.")
