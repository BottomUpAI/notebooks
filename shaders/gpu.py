"""Plumbing for the shader notebooks: running a WGSL shader on the GPU.

    from gpu import render, live
    picture = render(code, 120, 200)     # an array like the NumPy pictures: (rows, columns, 3), colors from 0 to 1
    live(code)                           # a widget that redraws about 30 times a second

`code` is WGSL that defines

    fn shade(pos: vec2f) -> vec3f

`pos` is the center of the pixel being colored, in pixels: (col + 0.5, row + 0.5), with row 0 at the top.
Two more names are there for the shader to read: `size`, the picture's (width, height) in pixels,
and `time`, in seconds (always 0 in `render`).
"""
import time as _time

import numpy as np
import wgpu

# Appended after the shader, so the line numbers in an error message are the lines of the shader itself.
_WRAPPER = """
struct Globals { size: vec2f, time: f32, unused: f32 }
@group(0) @binding(0) var<uniform> globals: Globals;

var<private> size: vec2f;
var<private> time: f32;

@vertex
fn vertex_main(@builtin(vertex_index) index: u32) -> @builtin(position) vec4f {
    // One triangle large enough to cover the whole picture.
    var corners = array<vec2f, 3>(vec2f(-1.0, -1.0), vec2f(3.0, -1.0), vec2f(-1.0, 3.0));
    return vec4f(corners[index], 0.0, 1.0);
}

@fragment
fn fragment_main(@builtin(position) position: vec4f) -> @location(0) vec4f {
    size = globals.size;
    time = globals.time;
    return vec4f(shade(position.xy), 1.0);
}
"""

# Colors are stored as given, with no sRGB curve applied, so the numbers match the NumPy pictures.
_FORMAT = "rgba8unorm"

_device = None


def _get_device():
    global _device
    if _device is None:
        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        _device = adapter.request_device_sync()
    return _device


def _painter(code, canvas):
    """Set a canvas up to draw the shader. Returns paint(seconds), which draws one frame."""
    device = _get_device()
    context = canvas.get_wgpu_context()
    context.configure(device=device, format=_FORMAT)

    module = device.create_shader_module(code=code + _WRAPPER)
    pipeline = device.create_render_pipeline(
        layout="auto",
        vertex={"module": module, "entry_point": "vertex_main"},
        fragment={"module": module, "entry_point": "fragment_main", "targets": [{"format": _FORMAT}]},
        primitive={"topology": "triangle-list"},
    )
    globals_buffer = device.create_buffer(size=16, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
    bind_group = device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[{"binding": 0, "resource": {"buffer": globals_buffer, "offset": 0, "size": 16}}],
    )

    def paint(seconds):
        texture = context.get_current_texture()
        width, height = texture.size[:2]
        device.queue.write_buffer(globals_buffer, 0, np.array([width, height, seconds, 0], np.float32).tobytes())
        encoder = device.create_command_encoder()
        render_pass = encoder.begin_render_pass(
            color_attachments=[
                {"view": texture.create_view(), "clear_value": (0, 0, 0, 1), "load_op": "clear", "store_op": "store"}
            ]
        )
        render_pass.set_pipeline(pipeline)
        render_pass.set_bind_group(0, bind_group)
        render_pass.draw(3)
        render_pass.end()
        device.queue.submit([encoder.finish()])

    return paint


def render(code, height, width, time=0.0):
    """Run the shader once for every pixel and return the picture: (height, width, 3), colors from 0 to 1."""
    from rendercanvas.offscreen import OffscreenRenderCanvas

    canvas = OffscreenRenderCanvas(size=(width, height), pixel_ratio=1)
    paint = _painter(code, canvas)
    canvas.request_draw(lambda: paint(time))
    image = np.asarray(canvas.draw())
    canvas.close()
    return image[:, :, :3].astype(float) / 255


def live(code, height=360, width=600):
    """Show the shader in a widget that redraws about 30 times a second. `time` counts seconds from the first frame.

    `height` and `width` are the widget's size on the page. The picture itself has at least that many pixels,
    and more on a high-resolution screen: the shader reads the real numbers from `size`.
    """
    from rendercanvas.jupyter import RenderCanvas

    canvas = RenderCanvas(size=(width, height), update_mode="continuous", max_fps=30)
    canvas.resizable = False
    paint = _painter(code, canvas)
    start = _time.perf_counter()
    canvas.request_draw(lambda: paint(_time.perf_counter() - start))
    return canvas
