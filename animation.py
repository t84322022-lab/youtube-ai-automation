def setup_camera(beats, durations):
    bpy.ops.object.camera_add(location=(0, -18, 5))

    camera = bpy.context.object
    camera.name = "CinematicDocumentaryCamera"
    camera.data.lens = 48
    camera.data.dof.use_dof = True
    camera.data.dof.focus_distance = 18
    camera.data.dof.aperture_fstop = 8.0

    bpy.context.scene.camera = camera

    frame = 1

    for i, duration in enumerate(durations):
        cx = i * SCENE_GAP

        loc = Vector((cx, -18, 5.0))
        target = Vector((cx, 0, 0))

        camera.location = loc
        camera.rotation_euler = (
            target - loc
        ).to_track_quat("-Z", "Y").to_euler()

        camera.keyframe_insert(
            data_path="location",
            frame=frame
        )

        camera.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        frame += max(
            1,
            int(round(duration * RENDER_FPS))
        )

    return camera