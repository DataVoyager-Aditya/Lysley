# Encodes rendered PNG frames into a scroll-scrubbable H.264 MP4 (short keyframe interval, no B-frames),
# optionally downscaled, using Blender's video sequencer.
# blender.exe -b --factory-startup --python encode_scrub.py -- <frames dir> <glob> <out.mp4> <width> <height>
import bpy, glob, os, sys

src_dir, pattern, out_path, w, h = sys.argv[sys.argv.index('--') + 1:]
w, h = int(w), int(h)
files = sorted(glob.glob(os.path.join(src_dir, pattern)))
if not files:
    raise SystemExit('no frames')
scn = bpy.context.scene
r = scn.render
r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
r.fps = 24
scn.frame_start, scn.frame_end = 1, len(files)
try:
    scn.view_settings.view_transform = 'Standard'
except TypeError:
    pass
se = scn.sequence_editor_create()
strips = se.strips if hasattr(se, 'strips') else se.sequences
st = strips.new_image(name='frames', filepath=files[0], channel=1, frame_start=1)
for f in files[1:]:
    st.elements.append(os.path.basename(f))
st.frame_final_duration = len(files)
probe = bpy.data.images.load(files[0]); iw, ih = probe.size[:]; bpy.data.images.remove(probe)
st.transform.scale_x = w / iw
st.transform.scale_y = h / ih
r.use_sequencer = True
if hasattr(r.image_settings, 'media_type'):
    r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'
ff = r.ffmpeg
ff.format = 'MPEG4'
ff.codec = 'H264'
for crf in ('HIGH', 'PERC_LOSSLESS'):
    try:
        ff.constant_rate_factor = crf
        break
    except TypeError:
        continue
try:
    ff.ffmpeg_preset = 'BEST'
except TypeError:
    pass
ff.gopsize = 6
if hasattr(ff, 'use_max_b_frames'):
    ff.use_max_b_frames = True
    ff.max_b_frames = 0
r.filepath = out_path
bpy.ops.render.render(animation=True)
print('ENCODED', out_path, len(files), 'frames', w, 'x', h)
