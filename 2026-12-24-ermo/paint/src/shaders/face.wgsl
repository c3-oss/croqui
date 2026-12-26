// The interface: triangles in points, colours already multiplied by alpha, blended as the screen shows them.

struct Glass { size: vec2f, spare: vec2f }
@group(0) @binding(30) var<uniform> glass: Glass;
@group(1) @binding(3) var sheet: texture_2d<f32>;
@group(1) @binding(4) var sheet_: sampler;

struct Face { @builtin(position) at: vec4f, @location(0) uv: vec2f, @location(1) color: vec4f }
@vertex fn face_v(@location(0) at: vec2f, @location(1) uv: vec2f, @location(2) color: vec4f) -> Face {
    return Face(vec4f(at.x / glass.size.x * 2.0 - 1.0, 1.0 - at.y / glass.size.y * 2.0, 0.0, 1.0), uv, color);
}
@fragment fn face_f(v: Face) -> @location(0) vec4f { return v.color * textureSample(sheet, sheet_, v.uv); }
