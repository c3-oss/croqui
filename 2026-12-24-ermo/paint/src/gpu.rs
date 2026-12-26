//! Hands the scene to the GPU: Metal on a Mac, DirectX 12 on Windows, Vulkan on Linux, WebGPU or WebGL 2 in a browser.

use crate::face::{Face, InterfaceFrame};
use crate::load::{Done, Goal, Loader, Order, Picture, SOIL, SOIL_MIPS};
use crate::motes::{Mote, Motes, flicker, hash};
use crate::rows::{Block, ROW};
use crate::scene::*;
use crate::sheet::{Mask, Pixels, Sheet};
use bytemuck::{Pod, Zeroable};
use std::cell::OnceCell;
use std::collections::{HashMap, VecDeque};
use std::f32::consts::PI;
use std::sync::{Arc, Mutex};
use crate::scene::Surface;
use wgpu::*;
#[cfg(not(target_arch = "wasm32"))]
use std::time::Instant;
#[cfg(target_arch = "wasm32")]
use web_time::Instant;

/// Points on each side of the field of light.
const SIDE: u32 = 384;
const LEVELS: usize = 4;
const JUMPS: [f32; 9] = [192.0, 96.0, 48.0, 24.0, 12.0, 6.0, 3.0, 2.0, 1.0];
const SHADE: u32 = 1536;
/// Props that throw their own outline at once.
const OUTLINES: usize = 80;
/// `Sky::key_soft` from which the key light is no sun, as in `dark_f`.
const MOON: f32 = 0.6;
const LAMPS: usize = 128;
/// Inner pixels to a pixel of a sheet at which more would show nothing new.
const FINEST: f32 = 1.05;
/// Light of a lamp of power 1 against the light of the sky.
const LAMP: f32 = 3.2;
const TILE: u32 = 64;
const BLOOMS: usize = 6;
const MOST_PUTS: usize = 4096;
const MOST_MATTER: usize = 1024;
const MOST_MOTES: usize = 6000;
const MOST_MARKS: usize = 128;
/// Bytes that go to the GPU in one picture while sheets arrive.
const SLICE: usize = if cfg!(target_arch = "wasm32") { 4 << 20 } else { 12 << 20 };

const RGBA: TextureFormat = TextureFormat::Rgba8Unorm;
const HALF: TextureFormat = TextureFormat::Rgba16Float;
const ONE: TextureFormat = TextureFormat::R16Float;
const DEPTH: TextureFormat = TextureFormat::Depth32Float;

#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct Globals {
    size: [f32; 2], scale: f32, time: f32, cam: [f32; 2], last: [f32; 2], field: [f32; 2], old_field: [f32; 2],
    grain: f32, old_grain: f32, old_scale: f32, inside: f32, map: [f32; 2], wet: f32, haze: f32,
    ambient: [f32; 4], key: [f32; 4], sun: [f32; 4], slant: [f32; 2], wind: [f32; 2], fog: [f32; 4], air: [f32; 4], reveal: [f32; 4],
    film: [f32; 4], lift: [f32; 4], gamma: [f32; 4], gain: [f32; 4], screen: [f32; 4], more: [f32; 4], heat: [[f32; 4]; 8], store: [f32; 4], roofs: [[f32; 4]; 8],
}
#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct RawLamp { spot: [f32; 4], tint: [f32; 4], aim: [f32; 4] }
#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct RawMatter { spot: [f32; 4], glow: [f32; 4], skin: [f32; 4], turn: [f32; 4] }
#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct RawMark { spot: [f32; 4], shape: [f32; 4], tone: [f32; 4], how: [f32; 4] }
#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct Put { at: [f32; 4], cut: [f32; 4], foot: [f32; 4], tint: [f32; 4], flash: [f32; 4], outline: [f32; 4], more: [f32; 4], how: [f32; 4] }
#[repr(C)]
#[derive(Clone, Copy, Pod, Zeroable, Default)]
struct Stuff { mean: [f32; 4], how: [f32; 4], tint: [f32; 4], glow: [f32; 4] }

pub(crate) fn texture(device: &Device, w: u32, h: u32, layers: u32, mips: u32, format: TextureFormat, drawn: bool) -> Texture {
    let usage = TextureUsages::TEXTURE_BINDING | if drawn { TextureUsages::RENDER_ATTACHMENT } else { TextureUsages::COPY_DST };
    device.create_texture(&TextureDescriptor { label: None, size: Extent3d { width: w.max(1), height: h.max(1), depth_or_array_layers: layers }, mip_level_count: mips, sample_count: 1, dimension: TextureDimension::D2, format, usage, view_formats: &[], texture_binding_view_dimension: None })
}
pub(crate) fn write(queue: &Queue, t: &Texture, layer: u32, mip: u32, at: [u32; 2], size: [u32; 2], bytes: &[u8]) {
    let step = t.format().block_copy_size(None).expect("a plain format");
    queue.write_texture(TexelCopyTextureInfo { texture: t, mip_level: mip, origin: Origin3d { x: at[0], y: at[1], z: layer }, aspect: TextureAspect::All }, bytes, TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(size[0] * step), rows_per_image: None }, Extent3d { width: size[0], height: size[1], depth_or_array_layers: 1 });
}
fn view(t: &Texture) -> TextureView { t.create_view(&TextureViewDescriptor::default()) }
fn stack(t: &Texture) -> TextureView { t.create_view(&TextureViewDescriptor { dimension: Some(TextureViewDimension::D2Array), ..Default::default() }) }

/// A pipeline, made when it is first needed, and the numbers of what it reads in group 0.
struct Pipe { name: &'static str, pipe: OnceCell<RenderPipeline>, make: Box<dyn Fn() -> RenderPipeline>, group: BindGroupLayout, reads: &'static [u32] }
impl Pipe { fn get(&self) -> &RenderPipeline { self.pipe.get_or_init(&self.make) } }
struct Pipes {
    matter: Pipe, seed: Pipe, jump: Pipe, far: Pipe, cascade: Pipe, box_: Pipe, dark: Pipe, soil: Pipe, ground: Pipe, sprite: Pipe,
    haze: Pipe, mirror: Pipe, light: Pipe, mark: Pipe, behind: Pipe, ghost: Pipe, mote: Pipe, rain: Pipe, flake: Pipe, first: Pipe, down: Pipe, up: Pipe, film: Pipe, film_shown: Pipe, grow: Pipe,
}
/// Pictures whose size follows the window and the inner scale.
struct Views { w: u32, h: u32, soil: [TextureView; 2], albedo: TextureView, slope: TextureView, place: TextureView, depth: TextureView, haze: TextureView, calm: TextureView, lit: [TextureView; 2], bloom: Vec<TextureView>, tiles: Texture, tiles_view: TextureView, film: TextureView }

struct Held { sheet: Sheet, mask: Mask, group: Option<BindGroup>, color: Option<TextureView>, relief: Option<TextureView>, ready: bool, gloss: Vec<f32>, bright: f32 }
struct Upload { goal: Goal, to: Texture, layer: u32, mip: u32, px: Picture, row: u32 }

/// Measures how long each pass keeps the GPU busy.
struct Watch { set: QuerySet, names: Vec<&'static str>, out: Buffer }
const MOST_PASSES: u32 = 64;

/// Finds the size at which pictures come in time, after plainer light has not been enough. It looks at sixty pictures at once, so that a single late one does not count.
#[derive(Debug, Default, PartialEq)]
struct Pace { step: usize, seen: u32, late: u32, sum: f32, good: u32, rest: u32, from: Option<(usize, f32)> }
/// Scale of the inner picture, and how many levels of detail are given up.
const STEPS: [(f32, u8); 6] = [(1.0, 0), (1.0, 1), (0.875, 1), (0.75, 1), (0.625, 2), (0.5, 2)];
/// Fewer rows than these turn grass and faces into daubs, whatever the pace.
const COARSEST: f32 = 675.0;
impl Pace {
    fn see(&mut self, took: f32) {
        (self.seen, self.late, self.sum) = (self.seen + 1, self.late + u32::from(took > 0.0195), self.sum + took.min(0.05));
        if self.seen < 60 { return }
        let (late, mean) = (self.late, self.sum / 60.0);
        (self.seen, self.late, self.sum) = (0, 0, 0.0);
        if self.rest > 0 { self.rest -= 1; return }
        if late > 40 {
            self.good = 0;
            if self.step + 1 < STEPS.len() { self.from.get_or_insert((self.step, mean)); self.step += 1 }
            // Small pictures that come no sooner are no help: something else is slow, or the screen is.
            else if let Some((step, before)) = self.from.take() && mean > before * 0.93 { (self.step, self.rest) = (step, 120) }
        } else {
            self.from = None;
            self.good = if late < 4 { self.good + 1 } else { 0 };
            if self.good >= 25 && self.step > 0 { (self.step, self.good) = (self.step - 1, 0) }
        }
    }
}

/// The place and the state for which the store of soil was filled.
#[derive(Clone, Copy)]
struct Kept { at: [i64; 2], as_: [u32; 4] }

struct Window { surface: wgpu::Surface<'static>, config: SurfaceConfiguration, next: Option<wgpu::SurfaceTexture>, sent: [Option<wgpu::SubmissionIndex>; 2] }

impl Window {
    fn fetch(&self, device: &Device) -> Option<wgpu::SurfaceTexture> {
        match self.surface.get_current_texture() {
            CurrentSurfaceTexture::Success(t) | CurrentSurfaceTexture::Suboptimal(t) => Some(t),
            CurrentSurfaceTexture::Outdated | CurrentSurfaceTexture::Lost => { self.surface.configure(device, &self.config); None }
            _ => None,
        }
    }
}

/// How finely light is worked out: corners, shadows of lamps, and what puddles mirror. `Low` is for weak graphics.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Detail { Low, Normal, #[default] High }

/// How much the painter spends. `scale` is the size of the inner picture, 0.5 to 1; with `auto` first the detail and then the size fall when pictures come late, and climb back.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Quality { pub scale: f32, pub auto: bool, pub motes: f32, pub grain: bool, pub detail: Detail }
impl Default for Quality { fn default() -> Self { Quality { scale: 1.0, auto: true, motes: 1.0, grain: true, detail: Detail::High } } }

pub struct Painter {
    pub device: Device,
    pub queue: Queue,
    pub quality: Quality,
    /// The backend and the name of the GPU.
    pub about: String,
    window: Option<Window>, paper: Option<Texture>, size: (u32, u32), format: TextureFormat, most: u32,
    pipes: Pipes, face: Face, sheet_group: BindGroupLayout,
    globals: Buffer, lamps: Buffer, stuffs: Buffer, turns: Vec<Buffer>,
    puts: Buffer, matters: Buffer, motes_: Buffer, marks: Buffer,
    smooth: Sampler, again: Sampler, noises: TextureView,
    matter: [TextureView; 2], seeds: [TextureView; 2], far: TextureView, cascades: [TextureView; 2], light: [TextureView; 2], rows: Texture, shade: TextureView,
    cells: (TextureView, Texture), ids: Vec<u8>, soils: Texture, reliefs: Texture, soil_views: [TextureView; 2], map: (u32, u32), stuff: [Stuff; 16], soil_mean: [([f32; 3], [f32; 3]); 16], soil_names: Vec<String>, round: u32,
    views: Option<Views>, kept: Option<Kept>, odd: usize, last: Globals,
    held: HashMap<u32, Held>, next: u32, loader: Loader, uploads: VecDeque<Upload>, errors: Vec<String>, faults: Arc<Mutex<Vec<String>>>,
    motes: Motes, watch: Option<Watch>,
    clock: Option<Instant>, slow: f32, pace: Pace, open: HashMap<[u32; 3], f32>, opened: f64,
}

fn layout_entry(binding: u32) -> BindGroupLayoutEntry {
    let tex = |sample_type, view_dimension| BindingType::Texture { sample_type, view_dimension, multisampled: false };
    let ty = match binding {
        0 | 1 | 4 | 20 => BindingType::Buffer { ty: BufferBindingType::Uniform, has_dynamic_offset: false, min_binding_size: None },
        2 | 3 => BindingType::Sampler(SamplerBindingType::Filtering),
        15 => tex(TextureSampleType::Uint, TextureViewDimension::D2),
        5 | 22 | 23 => tex(TextureSampleType::Float { filterable: true }, TextureViewDimension::D2Array),
        16 => tex(TextureSampleType::Float { filterable: false }, TextureViewDimension::D2),
        _ => tex(TextureSampleType::Float { filterable: true }, TextureViewDimension::D2),
    };
    BindGroupLayoutEntry { binding, visibility: ShaderStages::VERTEX_FRAGMENT, ty, count: None }
}

pub(crate) const SHADERS: &str = concat!(include_str!("shaders/common.wgsl"), include_str!("shaders/field.wgsl"), include_str!("shaders/ground.wgsl"), include_str!("shaders/sprite.wgsl"), include_str!("shaders/light.wgsl"), include_str!("shaders/film.wgsl"), include_str!("shaders/mote.wgsl"), include_str!("shaders/face.wgsl"));

/// The shaders, or others from the file that `PAINT_WGSL` names, to try things without a build.
fn trial() -> String { if cfg!(debug_assertions) && let Some(s) = std::env::var("PAINT_WGSL").ok().and_then(|p| std::fs::read_to_string(p).ok()) { s } else { SHADERS.into() } }

/// The counter that wgpu adds to every loop costs a sixth of a frame.
fn compiled(device: &Device) -> ShaderModule {
    let what = ShaderModuleDescriptor { label: Some("ermo"), source: ShaderSource::Wgsl(trial().into()) };
    // Safety: every loop in these shaders has a fixed end.
    unsafe { device.create_shader_module_trusted(what, ShaderRuntimeChecks { force_loop_bounding: false, ..ShaderRuntimeChecks::checked() }) }
}

impl Pipes {
    fn new(device: &Device, module: &ShaderModule, sheet: &BindGroupLayout, shown: TextureFormat) -> Pipes {
        const FOURS: [VertexAttribute; 8] = vertex_attr_array![0 => Float32x4, 1 => Float32x4, 2 => Float32x4, 3 => Float32x4, 4 => Float32x4, 5 => Float32x4, 6 => Float32x4, 7 => Float32x4];
        let make = |vertex: &'static str, fragment: &'static str, fours: usize, strip: bool, sheets: bool, formats: &[TextureFormat], blend: Option<BlendState>, depth: Option<CompareFunction>, reads: &'static [u32]| {
            let entries: Vec<_> = reads.iter().map(|&b| layout_entry(b)).collect();
            let group = device.create_bind_group_layout(&BindGroupLayoutDescriptor { label: Some(fragment), entries: &entries });
            let both = [Some(&group), Some(sheet)];
            let layout = device.create_pipeline_layout(&PipelineLayoutDescriptor { label: Some(fragment), bind_group_layouts: if sheets { &both } else { &both[..1] }, immediate_size: 0 });
            let targets: Vec<_> = formats.iter().map(|&format| Some(ColorTargetState { format, blend, write_mask: ColorWrites::ALL })).collect();
            let (device, module) = (device.clone(), module.clone());
            let make = Box::new(move || {
                let buffers = [Some(VertexBufferLayout { array_stride: fours as u64 * 16, step_mode: VertexStepMode::Instance, attributes: &FOURS[..fours] })];
                device.create_render_pipeline(&RenderPipelineDescriptor {
                    label: Some(fragment), layout: Some(&layout),
                    vertex: VertexState { module: &module, entry_point: Some(vertex), compilation_options: Default::default(), buffers: if fours > 0 { &buffers } else { &[] } },
                    primitive: PrimitiveState { topology: if strip { PrimitiveTopology::TriangleStrip } else { PrimitiveTopology::TriangleList }, ..Default::default() },
                    depth_stencil: depth.map(|c| DepthStencilState { format: DEPTH, depth_write_enabled: Some(true), depth_compare: Some(c), stencil: Default::default(), bias: Default::default() }),
                    multisample: Default::default(),
                    fragment: Some(FragmentState { module: &module, entry_point: Some(fragment), compilation_options: Default::default(), targets: &targets }),
                    multiview_mask: None, cache: None,
                })
            });
            Pipe { name: fragment, pipe: OnceCell::new(), make, group, reads }
        };
        let blend = |src, dst, operation| BlendComponent { src_factor: src, dst_factor: dst, operation };
        use BlendFactor::{One, OneMinusSrcAlpha, SrcAlpha};
        let most = Some(BlendState { color: blend(One, One, BlendOperation::Max), alpha: blend(One, One, BlendOperation::Max) });
        let over = Some(BlendState { color: blend(SrcAlpha, OneMinusSrcAlpha, BlendOperation::Add), alpha: blend(One, OneMinusSrcAlpha, BlendOperation::Add) });
        let shine = Some(BlendState { color: blend(One, OneMinusSrcAlpha, BlendOperation::Add), alpha: blend(One, OneMinusSrcAlpha, BlendOperation::Add) });
        let add = Some(BlendState { color: blend(One, One, BlendOperation::Add), alpha: blend(One, One, BlendOperation::Add) });
        let full = |f: &'static str, format: TextureFormat, blend, reads: &'static [u32]| make("everywhere", f, 0, false, false, &[format], blend, None, reads);
        const SHAPE: [TextureFormat; 3] = [RGBA, RGBA, HALF];
        Pipes {
            matter: make("matter_v", "matter_f", 4, true, false, &[HALF, HALF], None, None, &[0, 4]),
            seed: full("seed_f", HALF, None, &[6]), jump: full("jump_f", HALF, None, &[1, 8]), far: full("far_f", HALF, None, &[6, 7, 8]),
            cascade: full("cascade_f", HALF, None, &[0, 1, 2, 6, 7, 9, 10, 11]),
            box_: make("box_v", "box_f", 4, false, false, &[ONE], most, None, &[0]),
            dark: make("dark_v", "dark_f", 8, true, true, &[ONE], most, None, &[0]),
            soil: make("everywhere", "soil_f", 0, false, false, &[RGBA, RGBA], None, None, &[0, 3, 5, 20, 21, 22, 23]),
            ground: make("everywhere", "ground_f", 0, false, false, &SHAPE, over, Some(CompareFunction::Always), &[0, 3, 5, 20, 21, 22, 23, 26, 27]),
            sprite: make("sprite_v", "sprite_f", 8, true, true, &SHAPE, over, Some(CompareFunction::LessEqual), &[0, 2, 3, 5, 19]),
            haze: full("haze_f", HALF, None, &[0, 1, 2, 3, 4, 5, 11, 14, 15]),
            mirror: full("mirror_f", HALF, None, &[0, 2, 13, 14, 19]),
            light: full("light_f", HALF, None, &[0, 2, 3, 4, 5, 9, 11, 12, 13, 14, 15, 16, 17, 18, 21, 28]),
            mark: make("mark_v", "mark_f", 4, true, false, &[HALF], shine, None, &[0, 3, 5, 14]),
            behind: make("sprite_v", "behind_f", 8, true, true, &[HALF], shine, None, &[0, 2, 14, 19]),
            ghost: make("sprite_v", "ghost_f", 8, true, true, &[HALF], shine, None, &[0, 2, 3, 4, 5, 9, 11, 14, 15, 16, 17, 18, 19, 21]),
            mote: make("mote_v", "mote_f", 4, true, false, &[HALF], shine, None, &[0, 2, 3, 4, 5, 11, 14, 15]),
            rain: make("rain_v", "fall_f", 0, true, false, &[HALF], shine, None, &[0, 2, 4, 11, 14, 15]),
            flake: make("flake_v", "fall_f", 0, true, false, &[HALF], shine, None, &[0, 1, 2, 4, 11, 14, 15]),
            first: full("first_f", HALF, None, &[0, 2, 19]), down: full("down_f", HALF, None, &[2, 25]), up: full("up_f", HALF, add, &[2, 25]),
            film: full("film_f", RGBA, None, &[0, 2, 3, 5, 19, 25]), film_shown: full("film_f", shown, None, &[0, 2, 3, 5, 19, 25]),
            grow: full("grow_f", shown, None, &[1, 24]),
        }
    }
    /// Makes this many of the pipelines that are still missing.
    fn prepare(&self, most: usize) {
        let all = [&self.matter, &self.seed, &self.jump, &self.far, &self.cascade, &self.box_, &self.dark, &self.soil, &self.ground, &self.sprite, &self.haze, &self.mirror, &self.light, &self.mark, &self.behind, &self.ghost, &self.mote, &self.rain, &self.flake, &self.first, &self.down, &self.up, &self.film, &self.film_shown, &self.grow];
        for p in all.into_iter().filter(|p| p.pipe.get().is_none()).take(most) { p.get(); }
    }
}

impl Painter {
    /// Without a surface it draws on a paper of its own, which [`Painter::read`] gives back.
    pub async fn new(instance: &Instance, surface: Option<wgpu::Surface<'static>>, w: u32, h: u32) -> Result<Painter, String> {
        let adapter = instance.request_adapter(&RequestAdapterOptions { power_preference: PowerPreference::HighPerformance, compatible_surface: surface.as_ref(), ..Default::default() }).await.map_err(|e| format!("no GPU answers: {e}"))?;
        let info = adapter.get_info();
        let limits = Limits::downlevel_webgl2_defaults().using_resolution(adapter.limits());
        let (device, queue) = adapter.request_device(&DeviceDescriptor { label: None, required_limits: limits.clone(), required_features: adapter.features() & Features::TIMESTAMP_QUERY, ..Default::default() }).await.map_err(|e| format!("the GPU refused: {e}"))?;
        let faults: Arc<Mutex<Vec<String>>> = Arc::default();
        // On a page nobody sees a panic, so what goes wrong is told by `complaints`.
        #[cfg(target_arch = "wasm32")]
        { let to = faults.clone(); device.on_uncaptured_error(Arc::new(move |e: Error| if let Ok(mut f) = to.lock() && f.len() < 20 { f.push(e.to_string()) })) }
        let window = surface.map(|surface| {
            let can = surface.get_capabilities(&adapter);
            let format = can.formats.iter().copied().find(|f| !f.has_srgb_suffix()).unwrap_or(can.formats[0]);
            let mut config = surface.get_default_config(&adapter, w.max(1), h.max(1)).expect("the surface works with its own adapter");
            // On a Mac the queue of the screen holds a picture for three beats. The window keeps the pace there.
            (config.format, config.present_mode) = (format, if cfg!(target_os = "macos") { PresentMode::AutoNoVsync } else { PresentMode::AutoVsync });
            surface.configure(&device, &config);
            Window { surface, config, next: None, sent: [None, None] }
        });
        let format = window.as_ref().map_or(RGBA, |w| w.config.format);
        let module = compiled(&device);
        let tex = |binding| BindGroupLayoutEntry { binding, visibility: ShaderStages::VERTEX_FRAGMENT, ty: BindingType::Texture { sample_type: TextureSampleType::Float { filterable: true }, view_dimension: TextureViewDimension::D2, multisampled: false }, count: None };
        let sheet_group = device.create_bind_group_layout(&BindGroupLayoutDescriptor { label: Some("sheet"), entries: &[tex(0), tex(1), BindGroupLayoutEntry { binding: 2, visibility: ShaderStages::VERTEX_FRAGMENT, ty: BindingType::Sampler(SamplerBindingType::Filtering), count: None }] });
        let pipes = Pipes::new(&device, &module, &sheet_group, format);
        let face = Face::new(&device, &module, format);
        let buffer = |size: usize, usage| device.create_buffer(&BufferDescriptor { label: None, size: size as u64, usage: usage | BufferUsages::COPY_DST, mapped_at_creation: false });
        // What changes between passes of the same kind: a jump, a level of a cascade and whether it is the last, a kind of flake.
        let values = JUMPS.iter().map(|&j| [j, 0.0, 0.0, 0.0]).chain((0..LEVELS).map(|l| [l as f32, f32::from(u8::from(l == LEVELS - 1)), 0.0, 0.0])).chain((0..4).map(|k| [k as f32, 0.0, 0.0, 0.0])).chain([[4.0, 0.0, 0.0, 0.0], [1.0, 1.0, 0.0, 0.0]]);
        let turns = values.map(|v: [f32; 4]| { let b = buffer(16, BufferUsages::UNIFORM); queue.write_buffer(&b, 0, bytemuck::bytes_of(&v)); b }).collect();
        let noise = texture(&device, 256, 256, 2, 1, RGBA, false);
        for (i, p) in crate::noise::layers_of_noise().iter().enumerate() { write(&queue, &noise, i as u32, 0, [0, 0], [p.w, p.h], &p.px) }
        let cells = texture(&device, 1, 1, 1, 1, RGBA, false);
        let (soils, reliefs) = (texture(&device, 4, 4, 2, 1, RGBA, false), texture(&device, 4, 4, 2, 1, RGBA, false));
        let field = |n: u32| view(&texture(&device, n, n, 1, 1, HALF, true));
        let linear = SamplerDescriptor { mag_filter: FilterMode::Linear, min_filter: FilterMode::Linear, mipmap_filter: MipmapFilterMode::Linear, ..Default::default() };
        let smooth = device.create_sampler(&linear);
        let again = device.create_sampler(&SamplerDescriptor { address_mode_u: AddressMode::Repeat, address_mode_v: AddressMode::Repeat, anisotropy_clamp: if adapter.get_downlevel_capabilities().flags.contains(DownlevelFlags::ANISOTROPIC_FILTERING) { 4 } else { 1 }, ..linear });
        let plain = Stuff { mean: [0.11, 0.105, 0.095, 0.0], how: [8.0, 1.0, 0.7, 0.0], tint: [1.0; 4], glow: [0.0; 4] };
        Ok(Painter {
            most: limits.max_texture_dimension_2d,
            about: format!("{:?} · {}", info.backend, info.name), quality: Quality { detail: if info.backend == wgpu::Backend::Gl { Detail::Normal } else { Detail::High }, ..Quality::default() }, window, paper: None, size: (w.max(1), h.max(1)), format, pipes, face, sheet_group,
            globals: buffer(size_of::<Globals>(), BufferUsages::UNIFORM), lamps: buffer(size_of::<RawLamp>() * LAMPS, BufferUsages::UNIFORM), stuffs: buffer(size_of::<Stuff>() * 16, BufferUsages::UNIFORM), turns,
            puts: buffer(size_of::<Put>() * MOST_PUTS, BufferUsages::VERTEX), matters: buffer(size_of::<RawMatter>() * MOST_MATTER, BufferUsages::VERTEX), motes_: buffer(size_of::<Mote>() * MOST_MOTES, BufferUsages::VERTEX), marks: buffer(size_of::<RawMark>() * MOST_MARKS, BufferUsages::VERTEX),
            smooth, again, noises: stack(&noise),
            matter: [field(SIDE), field(SIDE)], seeds: [field(SIDE), field(SIDE)], far: field(SIDE), cascades: [field(SIDE), field(SIDE)], light: [field(SIDE), field(SIDE)],
            rows: texture(&device, ROW as u32, LAMPS as u32, 1, 1, TextureFormat::Rgba32Float, false), shade: view(&texture(&device, SHADE, SHADE, 1, 1, ONE, true)),
            cells: (view(&cells), cells), ids: vec![0], soil_views: [stack(&soils), stack(&reliefs)], soils, reliefs, map: (0, 0), stuff: [plain; 16], soil_mean: [([0.0; 3], [0.0; 3]); 16], soil_names: vec![], round: 0,
            views: None, kept: None, odd: 0, last: Globals::default(), held: HashMap::new(), next: 0, loader: Loader::default(), uploads: VecDeque::new(), errors: vec![], faults,
            motes: Motes::default(), watch: None, clock: None, slow: 0.016, pace: Pace::default(), open: HashMap::new(), opened: 0.0, device, queue,
        })
    }

    /// Reads the shaders again, to compare several on the same scene.
    #[cfg(all(debug_assertions, not(target_arch = "wasm32")))]
    pub fn reshade(&mut self) {
        self.pipes = Pipes::new(&self.device, &compiled(&self.device), &self.sheet_group, self.format);
    }

    pub fn resize(&mut self, w: u32, h: u32) {
        self.size = (w.clamp(1, self.most), h.clamp(1, self.most));
        if let Some(win) = &mut self.window && (win.config.width, win.config.height) != self.size { win.next = None; (win.config.width, win.config.height) = self.size; win.surface.configure(&self.device, &win.config) }
    }
    pub fn size(&self) -> (u32, u32) { self.size }
    /// Goes between metres and pixels of the window.
    pub fn view(&self, camera: &Camera) -> View { View { camera: *camera, w: self.size.0 as f32, h: self.size.1 as f32 } }

    /// Reads the frames at once and leaves the pictures to be decoded and sent while the game goes on. Without a relief everything in it stands upright until `add_relief` brings it.
    pub fn add_sheet(&mut self, name: &str, color: Vec<u8>, relief: Vec<u8>, json: &str) -> Result<SheetId, String> {
        let sheet = Sheet::read(name, json)?;
        let mut gloss = vec![0.3; sheet.frames.len()];
        for (n, &i) in &sheet.names { gloss[i as usize] = if n.starts_with("puddle") { 1.0 } else if n.starts_with("oil") { 0.75 } else if n.starts_with("frost") { 0.6 } else { 0.3 } }
        self.next += 1;
        let more = if relief.is_empty() { sheet.frames.iter().flat_map(|f| [f.x, f.y, f.w, f.h]).flat_map(|v| (v as u16).to_le_bytes()).collect() } else { vec![] };
        self.held.insert(self.next, Held { sheet, mask: Mask::default(), group: None, color: None, relief: None, ready: false, gloss, bright: 0.1 });
        self.loader.ask(Order { goal: Goal::Sheet(self.next), color, relief, more });
        Ok(SheetId(self.next))
    }
    /// The relief of a sheet that was added without one.
    pub fn add_relief(&mut self, id: SheetId, relief: Vec<u8>) { if self.held.contains_key(&id.0) { self.loader.ask(Order { goal: Goal::Relief(id.0), color: vec![], relief, more: vec![] }) } }
    /// The relief of a material that `set_ground` got without one.
    pub fn ground_relief(&mut self, name: &str, relief: Vec<u8>) { if let Some(i) = self.soil_names.iter().position(|n| n == name) { self.loader.ask(Order { goal: Goal::Bumps { layer: i as u32, round: self.round }, color: vec![], relief, more: vec![] }) } }
    /// What a sheet holds. An unknown id gives an empty one.
    pub fn sheet(&self, id: SheetId) -> &Sheet { static NONE: std::sync::LazyLock<Sheet> = std::sync::LazyLock::new(Sheet::default); self.held.get(&id.0).map_or(&NONE, |h| &h.sheet) }
    pub fn ready(&self, id: SheetId) -> bool { self.held.get(&id.0).is_some_and(|h| h.ready) }
    pub fn drop_sheet(&mut self, id: SheetId) { self.held.remove(&id.0); self.uploads.retain(|u| u.goal != Goal::Sheet(id.0) && u.goal != Goal::Relief(id.0)); }
    /// Pictures of sheets and ground that are still on their way.
    pub fn loading(&self) -> usize { self.loader.waiting + self.uploads.len() }
    /// What could not be decoded since the last call.
    pub fn complaints(&mut self) -> Vec<String> { let mut all = std::mem::take(&mut self.errors); if let Ok(mut f) = self.faults.lock() { all.append(&mut f) } all }
    #[cfg(not(target_arch = "wasm32"))]
    pub fn finish_loading(&mut self) { while let Some((goal, done)) = self.loader.wait() { self.arrived(goal, done); self.send(usize::MAX) } }

    /// The ground of a map: up to sixteen materials and the number of one for each square metre, row by row. Forgets what was burning before.
    pub fn set_ground(&mut self, materials: Vec<Material>, w: u32, h: u32, cells: &[u8]) -> Result<(), String> {
        if materials.is_empty() || materials.len() > 16 { return Err(format!("a ground has 1 to 16 materials, not {}", materials.len())) }
        if cells.len() != (w * h) as usize || w == 0 || h == 0 { return Err(format!("{} squares for a ground of {w} by {h}", cells.len())) }
        let n = materials.len() as u32;
        self.ids = cells.iter().map(|&c| c.min(n as u8 - 1)).collect();
        let t = texture(&self.device, w, h, 1, 1, RGBA, false);
        (self.cells, self.map) = ((view(&t), t), (w, h));
        // An array of a single layer is no array for WebGL 2.
        self.soils = texture(&self.device, SOIL, SOIL, n.max(2), SOIL_MIPS, RGBA, false);
        self.reliefs = texture(&self.device, SOIL / 2, SOIL / 2, n.max(2), SOIL_MIPS - 1, RGBA, false);
        self.soil_views = [stack(&self.soils), stack(&self.reliefs)];
        self.round += 1;
        self.kept = None;
        self.uploads.retain(|u| matches!(u.goal, Goal::Sheet(_) | Goal::Relief(_)));
        self.soil_names = materials.iter().map(|m| m.name.clone()).collect();
        self.motes.clear();
        for (i, m) in materials.into_iter().enumerate() {
            let (kind, tint) = match m.surface { Surface::Dry => (0.0, [m.tint[0], m.tint[1], m.tint[2], m.pools]), Surface::Water { depth, color } => (1.0, [color[0], color[1], color[2], depth]), Surface::Void => (2.0, [0.0; 4]) };
            let beat = if m.name.contains("glass") { 0.012 } else { 0.05 };
            self.stuff[i] = Stuff { mean: [0.11 * m.tint[0], 0.105 * m.tint[1], 0.095 * m.tint[2], 0.0], how: [m.span.max(0.1), m.loose, m.ragged, kind], tint, glow: [0.0, 0.0, 0.0, beat] };
            if !m.color.is_empty() && m.relief.is_empty() {
                for mip in 0..SOIL_MIPS - 1 { let side = SOIL / 2 >> mip; write(&self.queue, &self.reliefs, i as u32, mip, [0, 0], [side, side], &[128, 128, 128, 60].repeat((side * side) as usize)) }
            }
            if !m.color.is_empty() { self.loader.ask(Order { goal: Goal::Soil { layer: i as u32, round: self.round }, color: m.color, relief: m.relief, more: m.glow }) }
        }
        self.lay_cells();
        Ok(())
    }

    fn arrived(&mut self, goal: Goal, done: Result<Done, String>) {
        let name = match goal { Goal::Sheet(id) | Goal::Relief(id) => self.held.get(&id).map(|h| h.sheet.name.clone()), Goal::Soil { layer, round } | Goal::Bumps { layer, round } => (round == self.round).then(|| format!("ground {layer}")) };
        let Some(name) = name else { return };
        let mut done = match done { Ok(d) => d, Err(e) => { self.errors.push(format!("{name}: {e}")); return } };
        match goal {
            Goal::Sheet(id) => {
                let held = self.held.get_mut(&id).expect("looked up above");
                let c = done.color.remove(0);
                let (w, h) = c.size();
                if w.max(h) > self.most { self.errors.push(format!("{name}: {w} x {h} is more than this GPU takes")); return }
                let to = texture(&self.device, w, h, 1, 1, RGBA, false);
                held.color = Some(view(&to));
                self.uploads.push_back(Upload { goal, to, layer: 0, mip: 0, px: c, row: 0 });
                if held.relief.is_some() && done.relief.is_empty() { done.mask.high = std::mem::take(&mut held.mask.high) } else {
                    if done.relief.is_empty() {
                        let stand = held.sheet.upright();
                        done.mask.raise(&stand);
                        done.relief.push(Picture::Here(stand));
                    }
                    let px = done.relief.remove(0);
                    let (w, h) = px.size();
                    let to = texture(&self.device, w, h, 1, 1, RGBA, false);
                    held.relief = Some(view(&to));
                    self.uploads.push_back(Upload { goal, to, layer: 0, mip: 0, px, row: 0 });
                }
                (held.mask, held.bright) = (done.mask, (done.mean[0].max(0.02) / held.sheet.lift).min(0.9));
            }
            Goal::Relief(id) => {
                let held = self.held.get_mut(&id).expect("looked up above");
                let px = done.relief.remove(0);
                let (w, h) = px.size();
                let to = texture(&self.device, w, h, 1, 1, RGBA, false);
                held.relief = Some(view(&to));
                if held.mask.high.is_empty() || held.mask.high.len() == done.mask.high.len() { held.mask.high = done.mask.high }
                self.uploads.push_back(Upload { goal, to, layer: 0, mip: 0, px, row: 0 });
            }
            Goal::Bumps { layer, .. } => for (mip, px) in done.relief.into_iter().enumerate() { self.uploads.push_back(Upload { goal, to: self.reliefs.clone(), layer, mip: mip as u32, px, row: 0 }) },
            Goal::Soil { layer, .. } => {
                self.soil_mean[layer as usize] = (done.mean, done.hue);
                for (to, chain) in [(&self.soils, done.color), (&self.reliefs, done.relief)] { for (mip, px) in chain.into_iter().enumerate() { self.uploads.push_back(Upload { goal, to: to.clone(), layer, mip: mip as u32, px, row: 0 }) } }
            }
        }
    }
    fn send(&mut self, mut room: usize) {
        let mut laid = false;
        while room > 0 && let Some(u) = self.uploads.front_mut() {
            let (w, h) = u.px.size();
            let line = w as usize * 4;
            let rows = (h - u.row).min((room / line).max(1).min(u32::MAX as usize) as u32);
            let from = u.row as usize * line;
            write(&self.queue, &u.to, u.layer, u.mip, [0, u.row], [w, rows], &u.px.part(from, from + rows as usize * line));
            room = room.saturating_sub(rows as usize * line);
            u.row += rows;
            if u.row < h { continue }
            let goal = u.goal;
            self.uploads.pop_front();
            if self.uploads.iter().any(|o| o.goal == goal) { continue }
            match goal {
                Goal::Sheet(id) | Goal::Relief(id) => if !self.uploads.iter().any(|o| o.goal == Goal::Sheet(id) || o.goal == Goal::Relief(id)) && let Some(h) = self.held.get_mut(&id) && let (Some(a), Some(b)) = (&h.color, &h.relief) {
                    h.ready = true;
                    h.group = Some(self.device.create_bind_group(&BindGroupDescriptor { label: None, layout: &self.sheet_group, entries: &[BindGroupEntry { binding: 0, resource: BindingResource::TextureView(a) }, BindGroupEntry { binding: 1, resource: BindingResource::TextureView(b) }, BindGroupEntry { binding: 2, resource: BindingResource::Sampler(&self.smooth) }] }));
                },
                Goal::Bumps { .. } => laid = true,
                Goal::Soil { layer, .. } => { let i = layer as usize; let (m, hue) = self.soil_mean[i]; let s = &mut self.stuff[i]; s.mean = [m[0] * s.tint[0], m[1] * s.tint[1], m[2] * s.tint[2], 1.0]; s.glow = [hue[0], hue[1], hue[2], s.glow[3]]; laid = true }
            }
        }
        if laid { self.kept = None; self.lay_cells() }
    }

    /// Sends the squares of the ground, each with the light that the bright ones within some metres give back.
    fn lay_cells(&self) {
        let (w, h) = (self.map.0 as usize, self.map.1 as usize);
        let bright = self.stuff.map(|s| { let v = [s.mean[0], s.mean[1], s.mean[2]]; let l = (v[0] * 0.25 + v[1] * 0.64 + v[2] * 0.11 - 0.14) / 0.26; let l = l.clamp(0.0, 1.0); v.map(|v| v * l * l * (3.0 - 2.0 * l)) });
        let mut now: Vec<[f32; 3]> = self.ids.iter().map(|&i| bright[i as usize]).collect();
        for (n, step, lines, jump) in [(w, 1, h, w), (h, w, w, 1)] {
            let from = now.clone();
            for line in 0..lines { for i in 0..n {
                let (a, b) = (i.saturating_sub(7), (i + 8).min(n));
                now[line * jump + i * step] = (a..b).fold([0.0; 3], |s, k| std::array::from_fn(|c| s[c] + from[line * jump + k * step][c] / (b - a) as f32));
            } }
        }
        let px: Vec<u8> = self.ids.iter().zip(&now).flat_map(|(&i, v)| { let [r, g, b] = v.map(|v| (v.sqrt() * 255.0 + 0.5) as u8); [i, r, g, b] }).collect();
        write(&self.queue, &self.cells.1, 0, 0, [0, 0], [self.map.0, self.map.1], &px);
    }

    /// A picture for the interface: RGBA with straight alpha.
    pub fn register_picture(&mut self, w: u32, h: u32, rgba: &[u8]) -> egui::TextureId {
        let mut p = Pixels { w, h, px: rgba.to_vec() };
        crate::sheet::premultiply(&mut p);
        let t = texture(&self.device, w, h, 1, 1, RGBA, false);
        write(&self.queue, &t, 0, 0, [0, 0], [w, h], &p.px);
        self.face.register(&self.device, &view(&t), Some(t))
    }
    pub fn register_webp(&mut self, bytes: &[u8]) -> Result<(egui::TextureId, u32, u32), String> { let p = crate::sheet::decode(bytes)?; Ok((self.register_picture(p.w, p.h, &p.px), p.w, p.h)) }
    /// A whole sheet as a picture for the interface. Its frames are parts of it. Nothing until the sheet is ready.
    pub fn sheet_picture(&mut self, id: SheetId) -> Option<egui::TextureId> { let h = self.held.get(&id.0).filter(|h| h.ready)?; let color = h.color.as_ref()?; Some(self.face.register(&self.device, color, None)) }
    pub fn drop_picture(&mut self, id: egui::TextureId) { self.face.drop_picture(id) }

    /// Whether a pixel of a frame, counted from its corner, belongs to the picture.
    pub fn pick(&self, sheet: SheetId, frame: u32, px: f32, py: f32) -> bool {
        self.held.get(&sheet.0).is_some_and(|h| { let f = h.sheet.frame(frame); px >= 0.0 && py >= 0.0 && px < f.w && py < f.h && h.mask.at(f.x + px, f.y + py) })
    }
    /// The number of the sprite nearest to the viewer under a pixel of the window. Flat ones do not count, nor those that are nearly gone.
    pub fn under(&self, scene: &Scene, px: f32, py: f32) -> Option<usize> {
        let v = self.view(&scene.camera);
        let k = v.scale();
        let hit = |s: &Sprite| {
            let f = self.sheet(s.sheet).frame(s.frame);
            let (x, y) = v.to_screen(s.x, s.y, s.z - s.sink);
            let dx = (px - x) / (k * s.scale) * if s.mirror { -1.0 } else { 1.0 };
            self.pick(s.sheet, s.frame, dx + f.foot.0, (py - y) / (k * s.scale) + f.foot.1)
        };
        (0..scene.sprites.len()).filter(|&i| { let s = &scene.sprites[i]; !s.flat && s.fade > 0.4 && hit(s) }).max_by(|&a, &b| { let key = |i: usize| { let s = &scene.sprites[i]; s.x + s.y + f32::from(s.layer) * 0.05 }; key(a).total_cmp(&key(b)) })
    }

    fn fit(&mut self, w: u32, h: u32) {
        if self.views.as_ref().is_some_and(|v| (v.w, v.h) == (w, h)) { return }
        let make = |w: u32, h: u32, format| view(&texture(&self.device, w, h, 1, 1, format, true));
        let tiles = texture(&self.device, w.div_ceil(TILE), h.div_ceil(TILE) * 3, 1, 1, TextureFormat::Rgba32Uint, false);
        self.views = Some(Views { w, h, soil: [make(w, h, RGBA), make(w, h, RGBA)], albedo: make(w, h, RGBA), slope: make(w, h, RGBA), place: make(w, h, HALF), depth: make(w, h, DEPTH), haze: make(w.div_ceil(4), h.div_ceil(4), HALF), calm: make(w.div_ceil(2), h.div_ceil(2), HALF), lit: [make(w, h, HALF), make(w, h, HALF)], bloom: (1..=BLOOMS as u32).map(|i| make((w >> i).max(1), (h >> i).max(1), HALF)).collect(), tiles_view: view(&tiles), tiles, film: make(w, h, RGBA) });
        self.last.old_scale = 0.0;
        self.kept = None;
    }
    /// Which parts of the store of soil a picture has to work out, as x, y, width and height. Only what comes into view, unless something changed that shows everywhere.
    fn unseen(&mut self, g: &Globals) -> Vec<[u32; 4]> {
        let (w, h) = (g.size[0] as i64, g.size[1] as i64);
        let much = |v: f32| (v * 64.0).round() as u32;
        let now = Kept { at: [(g.cam[0] * g.scale).round() as i64, (g.cam[1] * g.scale).round() as i64], as_: [g.scale.to_bits(), much(g.wet), much(g.air[3]), much(g.more[2])] };
        let before = self.kept.replace(now);
        let Some(b) = before.filter(|b| b.as_ == now.as_ && (b.at[0] - now.at[0]).abs() < w && (b.at[1] - now.at[1]).abs() < h) else { return vec![[0, 0, w as u32, h as u32]] };
        // What is new along one side, cut where the store wraps.
        let side = |k: usize, long: i64| {
            let (was, is) = (b.at[k], now.at[k]);
            let (from, n) = if is > was { (was + long, is - was) } else { (is, was - is) };
            let from = from.rem_euclid(long);
            [(from, n.min(long - from)), (0, (from + n - long).max(0))].into_iter().filter(|r| r.1 > 0)
        };
        side(0, w).map(|(x, n)| [x as u32, 0, n as u32, h as u32]).chain(side(1, h).map(|(y, n)| [0, y as u32, w as u32, n as u32])).collect()
    }

    /// Falls quickly when pictures come late, climbs back slowly when they do not.
    fn pace(&mut self) {
        let now = Instant::now();
        let Some(before) = self.clock.replace(now) else { return };
        let took = (now - before).as_secs_f32();
        if took > 0.25 || self.loading() > 0 { return }
        self.slow += (took.min(0.05) - self.slow) * 0.06;
        if self.quality.auto { self.pace.see(took) } else { self.pace = Pace::default() }
    }
    /// Size of the inner picture at this moment, 0.5 to 1. With `auto` it does not go far beyond the detail that the sheets have at this zoom.
    pub fn inner_scale(&self, zoom: f32) -> f32 {
        let most = if self.quality.auto { FINEST / (self.size.1 as f32 / TALL * zoom.max(0.1)) } else { 1.0 };
        let least = if self.quality.auto { (COARSEST / self.size.1 as f32).clamp(0.5, 1.0) } else { 0.5 };
        // Steps, so that a zoom that glides does not make new pictures every time.
        (((self.quality.scale * STEPS[self.pace.step].0).max(least).min(most) * 16.0).ceil() / 16.0).clamp(0.5, 1.0)
    }
    /// Seconds between pictures, smoothed.
    pub fn pace_of_pictures(&self) -> f32 { self.slow }

    fn lamps_of(&self, scene: &Scene, g: &Globals) -> Vec<RawLamp> {
        let (w, h) = (g.size[0], g.size[1]);
        let mut list: Vec<(f32, RawLamp)> = scene.lamps.iter().chain(&self.motes.lamps).filter_map(|l| {
            let beat = flicker(l.flicker, scene.time, l.x.to_bits() ^ l.y.to_bits().rotate_left(9)) * l.power;
            if beat < 0.002 || l.radius <= 0.0 { return None }
            let (sx, sy) = pixel(g, l.x, l.y, l.z);
            let r = l.radius * PX * g.scale;
            if sx + r < 0.0 || sy + r < 0.0 || sx - r > w || sy - r > h { return None }
            let round = l.spread >= PI;
            let off = (sx - sx.clamp(0.0, w)).hypot(sy - sy.clamp(0.0, h)) / r;
            Some((beat * l.radius * (1.0 - 0.7 * off), RawLamp { spot: [l.x, l.y, l.z, l.radius], tint: [l.color[0] * beat * LAMP, l.color[1] * beat * LAMP, l.color[2] * beat * LAMP, l.shadow.clamp(0.0, 1.0)], aim: [l.aim.cos(), l.aim.sin(), if round { -2.0 } else { l.spread.cos() }, l.air.max(0.0)] }))
        }).collect();
        list.sort_by(|a, b| b.0.total_cmp(&a.0));
        list.truncate(LAMPS);
        list.into_iter().map(|l| l.1).collect()
    }
    /// Three lists for each tile of the picture, one below the other: the `most` lamps that give it most; the light of all that is weaker, and from what strength a lamp counts; the lamps whose image in a puddle falls there.
    /// Also says whether any tile has more lamps than its list holds.
    fn tiles_of(lamps: &[RawLamp], g: &Globals, across: u32, down: u32, most: usize) -> (Vec<u32>, bool) {
        let n = (across * down) as usize;
        let (mut best, mut images) = (vec![[(0f32, 255u8); 17]; n], vec![[(0f32, 255u8); 16]; if g.wet > 0.0 { n } else { 0 }]);
        let add = |list: &mut [(f32, u8)], mut now: (f32, u8)| for b in list { if now.0 > b.0 { std::mem::swap(&mut now, b) } };
        let force = |l: &RawLamp| l.tint[0].max(l.tint[1]).max(l.tint[2]);
        let near = |v: f32, t: u32| v - v.clamp((t * TILE) as f32, ((t + 1) * TILE) as f32);
        let span = |a: f32, b: f32, n: u32| ((a / TILE as f32).floor().max(0.0) as u32, ((b / TILE as f32).floor() as i64 + 1).clamp(0, i64::from(n)) as u32);
        let tiles = |((x0, x1), (y0, y1)): ((u32, u32), (u32, u32))| (y0..y1).flat_map(move |y| (x0..x1).map(move |x| (x, y)));
        let around = |l: &RawLamp| { let ((x, y), r) = (pixel(g, l.spot[0], l.spot[1], l.spot[2]), l.spot[3] * PX * g.scale); (x, y, r, (span(x - r, x + r, across), span(y - r, y + r, down))) };
        for (i, l) in lamps.iter().enumerate() {
            let (x, y, r, there) = around(l);
            let force = force(l) * if l.aim[2] > -1.5 { 1.5 } else { 1.0 };
            for (tx, ty) in tiles(there) {
                let q = (near(x, tx).powi(2) + near(y, ty).powi(2)) / (r * r);
                if q < 1.0 { add(&mut best[(ty * across + tx) as usize], (force * (1.0 - q).powi(2) / (0.3 + 8.0 * q), i as u8)) }
            }
            if images.is_empty() { continue }
            let (m, y) = (PX * g.scale, pixel(g, l.spot[0], l.spot[1], -l.spot[2]).1);
            for (tx, ty) in tiles((span(x - 0.7 * m, x + 0.7 * m, across), span(y - 2.8 * m, y + 2.8 * m, down))) { add(&mut images[(ty * across + tx) as usize], (force, i as u8)) }
        }
        let over = best.iter().any(|t| t[most].0 > 0.0);
        let mut rest = vec![[0f32; 4]; n];
        if over {
            // What a tile leaves out must be too weak in its neighbours as well.
            for y in 0..down { for x in 0..across { rest[(y * across + x) as usize][3] = tiles(((x.saturating_sub(1), (x + 2).min(across)), (y.saturating_sub(1), (y + 2).min(down)))).fold(0.0, |m, (a, b)| best[(b * across + a) as usize][most].0.max(m)) } }
            for l in lamps { for (tx, ty) in tiles(around(l).3) {
                let to = &mut rest[(ty * across + tx) as usize];
                if to[3] <= 0.0 { continue }
                let (x, y) = unproject(((tx as f32 + 0.5) * TILE as f32 - g.size[0] / 2.0) / g.scale + g.cam[0], ((ty as f32 + 0.5) * TILE as f32 - g.size[1] / 2.0) / g.scale + g.cam[1], 0.0);
                let a = reach(l, x, y);
                let a = a * (1.0 - ((a * force(l) - to[3]) / (1.5 * to[3])).clamp(0.0, 1.0));
                for k in 0..3 { to[k] += l.tint[k] * a }
            } }
        }
        let four = |t: &[(f32, u8)], most: usize| -> [u32; 4] { std::array::from_fn(|w| u32::from_le_bytes(std::array::from_fn(|b| if w * 4 + b < most { t[w * 4 + b].1 } else { 255 }))) };
        let mut out: Vec<u32> = best.iter().flat_map(|t| four(t, most)).collect();
        out.extend(rest.iter().flat_map(|r| r.map(f32::to_bits)));
        if images.is_empty() { out.resize(n * 12, u32::MAX) } else { out.extend(images.iter().flat_map(|t| four(t, 16))) }
        (out, over)
    }

    /// Which spots of nine rows of eleven are behind the part of a sprite that can open. Whoever must stay visible fills the seven in the middle. The rule is the one of `skin_of`.
    fn covers(&self, s: &Sprite, r: &Reveal) -> u128 {
        let h = &self.held[&s.sheet.0];
        let f = h.sheet.frame(s.frame);
        let ((x, y), (a, b)) = (project(r.x, r.y, 0.0), project(s.x, s.y, s.z));
        let hit = |i: i32, j: i32| {
            let (px, py) = (x + (i - 5) as f32 * 0.11 * PX, y - (j as f32 + 0.5) * 0.2 * RISE);
            let (u, v) = ((px - a) / s.scale * if s.mirror { -1.0 } else { 1.0 } + f.foot.0, (py - b) / s.scale + f.foot.1);
            if u < 0.0 || v < 0.0 || u >= f.w || v >= f.h { return false }
            h.mask.high(f.x + u, f.y + v).is_some_and(|z| { let z = z * h.sheet.zmax * s.scale + s.z; z > 1.1 && (py + z * RISE) / 40.0 > r.x + r.y + 0.5 })
        };
        (0..99).filter(|&k| hit(k % 11, k / 11)).fold(0, |all, k| all | 1 << k)
    }
    /// Opens what hides them together, and closes it again, within a quarter of a second. Strings and posts stay: a post is a narrow run in each row, a wall goes on beside them and branches spread.
    fn open_up(&mut self, scene: &Scene) {
        let took = (scene.time - self.opened).clamp(0.0, 0.1) as f32 * 4.0;
        self.opened = scene.time;
        let mut now = HashMap::new();
        if let Some(r) = scene.reveal.filter(|r| r.amount > 0.0) {
            let row = |bits: u128, j: u32| (bits >> (j * 11) & 2047) as u32;
            let share = |bits: u128| (0..9).map(|j| (row(bits, j) & 0b00111111100).count_ones()).sum::<u32>() as f32 / 63.0;
            let broad = |bits: u128| (0..9).any(|j| { let b = row(bits, j); b & b >> 1 & b >> 2 & b >> 3 != 0 }) || ((0..9).fold(0, |all, j| all | row(bits, j)) & 0b00111111100).count_ones() > 3;
            let over: Vec<(&Sprite, u128)> = scene.sprites.iter().filter(|s| s.veil && !s.flat && self.held.get(&s.sheet.0).is_some_and(|h| h.ready)).map(|s| (s, self.covers(s, &r))).map(|(s, bits)| (s, if broad(bits) { bits } else { 0 })).filter(|&(s, bits)| bits != 0 || self.open.contains_key(&place_of(s))).collect();
            let hidden = ((share(over.iter().fold(0, |all, o| all | o.1)) - 0.16) * 5.0).clamp(0.0, 1.0);
            for (s, bits) in over {
                let to = r.amount.min(1.0) * hidden * ((share(bits) - 0.08) * 8.0).clamp(0.0, 1.0);
                let was = self.open.get(&place_of(s)).copied().unwrap_or(0.0);
                let is = was + (to - was).clamp(-took, took);
                if is > 0.0 { now.insert(place_of(s), is); }
            }
        }
        self.open = now;
    }

    /// Props whose blocks fill little of their picture, such as signs, trees and mirrors on a post. The sun throws their own outline, and nothing of their blocks. Gives how each stands (from 2 it faces the light, from 3 and 4 it is along x and y), and which blocks are theirs.
    fn outlines(&self, scene: &Scene, g: &Globals) -> (HashMap<u32, f32>, Vec<bool>) {
        struct Prop { i: u32, x: f32, y: f32, wide: f32, high: f32, fill: f32, span: [f32; 4] }
        let mut bare = vec![false; scene.matter.len()];
        if scene.sky.inside || scene.sky.key_soft >= MOON { return (HashMap::new(), bare) }
        let cell = |v: f32| (v / 4.0).floor() as i32;
        let (mut props, mut cells): (Vec<Prop>, HashMap<(i32, i32), Vec<usize>>) = (vec![], HashMap::new());
        for (i, s) in scene.sprites.iter().enumerate() {
            if s.flat || s.shadow > 0.0 || s.rim > 0.0 || s.fade <= 0.5 || s.z > 0.5 { continue }
            let Some(h) = self.held.get(&s.sheet.0).filter(|h| h.ready) else { continue };
            let f = h.sheet.frame(s.frame);
            cells.entry((cell(s.x), cell(s.y))).or_default().push(props.len());
            props.push(Prop { i: i as u32, x: s.x, y: s.y, wide: f.w / PX * s.scale, high: f.foot.1 / RISE * s.scale, fill: 0.0, span: [0.0; 4] });
        }
        let owner: Vec<Option<usize>> = scene.matter.iter().map(|m| {
            let near = (-1..=1).flat_map(|a| (-1..=1).map(move |b| (a, b))).filter_map(|(a, b)| cells.get(&(cell(m.x) + a, cell(m.y) + b))).flatten();
            let (far, k) = near.map(|&k| ((props[k].x - m.x).hypot(props[k].y - m.y), k)).min_by(|a, b| a.0.total_cmp(&b.0))?;
            (far < props[k].wide * 0.75 + 0.3).then_some(k)
        }).collect();
        for (m, k) in scene.matter.iter().zip(&owner) {
            let Some(p) = k.map(|k| &mut props[k]) else { continue };
            // Who names what throws its shadow needs no outline, unless it is a mast.
            if m.shade { if !thin(m) { p.fill = f32::INFINITY } continue }
            p.fill += 4.0 * m.hx * m.hy;
            p.span = [p.span[0].min(m.x - m.hx - p.x), p.span[1].min(m.y - m.hy - p.y), p.span[2].max(m.x + m.hx - p.x), p.span[3].max(m.y + m.hy - p.y)];
        }
        let mut order: Vec<(f32, usize)> = props.iter().enumerate().filter(|(_, p)| p.high > 1.2 && p.fill < 0.22 * p.wide * p.high).filter_map(|(k, p)| {
            let (foot, end, r) = (pixel(g, p.x, p.y, 0.0), pixel(g, p.x + g.slant[0] * p.high, p.y + g.slant[1] * p.high, 0.0), p.wide * PX * g.scale);
            let seen = foot.0.max(end.0) + r > 0.0 && foot.0.min(end.0) - r < g.size[0] && foot.1.max(end.1) + r > 0.0 && foot.1.min(end.1) - r - p.high * RISE * g.scale < g.size[1];
            seen.then(|| ((foot.0 - g.size[0] / 2.0).hypot(foot.1 - g.size[1] / 2.0), k))
        }).collect();
        order.sort_by(|a, b| a.0.total_cmp(&b.0));
        // Where there are too many, the farthest dissolve, so that none comes at once when somebody walks. The part after the point says how far it is gone.
        let edge = order.get(OUTLINES).map_or(f32::INFINITY, |o| o.0);
        order.truncate(OUTLINES);
        let gone = |far: f32| if edge.is_finite() { 0.49 * (1.0 - (edge - far) / (0.15 * edge)).clamp(0.0, 1.0) } else { 0.0 };
        let of: HashMap<usize, f32> = order.iter().map(|&(far, k)| { let [a, b, c, d] = props[k].span; let (x, y) = (c - a, d - b); (k, if x > 1.4 && x > 2.2 * y { 3.0 } else if y > 1.4 && y > 2.2 * x { 4.0 } else { 2.0 } + gone(far)) }).collect();
        for (b, k) in bare.iter_mut().zip(&owner) { *b = k.is_some_and(|k| of.contains_key(&k)) }
        (of.into_iter().map(|(k, how)| (props[k].i, how)).collect(), bare)
    }

    /// Sprites as the GPU reads them, in the order in which they are drawn, and where the sheet changes.
    fn puts_of(&self, scene: &Scene, view_: &View, (outlines, bare): &(HashMap<u32, f32>, Vec<bool>)) -> (Vec<Put>, Vec<(u32, u32, u32)>, u32) {
        let mut order: Vec<(f32, u32)> = vec![];
        let mine = |x: f32, y: f32| scene.reveal.is_some_and(|r| (r.x - x).hypot(r.y - y) < 0.1);
        for (i, s) in scene.sprites.iter().enumerate() {
            let Some(h) = self.held.get(&s.sheet.0) else { continue };
            if !h.ready || s.fade <= 0.01 { continue }
            let f = h.sheet.frame(s.frame);
            let (px, py) = view_.to_screen(s.x, s.y, s.z);
            let k = view_.scale() * s.scale;
            let wide = f.w.max(f.h) * k;
            if !outlines.contains_key(&(i as u32)) && (px + wide < 0.0 || px - wide > view_.w || py + wide < 0.0 || py - f.foot.1.max(if s.flat { f.w } else { 0.0 }) * k > view_.h) { continue }
            order.push((if s.flat { -1e9 + f32::from(s.layer) * 1e4 + i as f32 } else { s.x + s.y + f32::from(s.layer) * 0.02 }, i as u32));
        }
        order.sort_by(|a, b| a.0.total_cmp(&b.0));
        let (mut puts, mut runs): (Vec<Put>, Vec<(u32, u32, u32)>) = (Vec::with_capacity(order.len() * 2), vec![]);
        let mut flats = 0;
        // Trunks and posts darken the ground around their feet, a little to the side away from the light.
        let (away, day) = ((scene.sky.key_from.sin(), scene.sky.key_from.cos()), if scene.sky.inside { 0.5 } else { 0.8 });
        let mut feet = Some(scene.matter.iter().zip(bare).filter(|&(m, &b)| !m.shade && (b || thin(m))).map(|(m, _)| {
            let r = m.hx.max(m.hy) * 0.9 + 0.22;
            Put { at: [m.x - away.1 * r * 0.35, m.y - away.0 * r * 0.35, 0.0, 1.0], foot: [r * 1.25, r * 0.95, 0.0, 0.0], tint: [0.0, 0.0, 0.0, day], how: [0.0, 0.0, 0.0, 2.0], ..Default::default() }
        }));
        for (_, i) in order {
            let s = &scene.sprites[i as usize];
            if puts.len() + 2 > MOST_PUTS { break }
            if !s.flat && let Some(all) = feet.take() {
                let first = puts.len();
                puts.extend(all.take(MOST_PUTS / 4));
                if puts.len() > first { runs.push((s.sheet.0, first as u32, (puts.len() - first) as u32)) }
            }
            let h = &self.held[&s.sheet.0];
            let f = h.sheet.frame(s.frame);
            let first = puts.len() as u32;
            if s.shadow > 0.0 && !s.flat {
                let r = (f.w / PX * 0.24).clamp(0.16, 2.5) * s.scale;
                puts.push(Put { at: [s.x, s.y, 0.0, 1.0], foot: [r * 1.25, r * 0.95, 0.0, 0.0], tint: [0.0, 0.0, 0.0, s.fade * s.shadow / (1.0 + s.z.max(0.0) * 0.8)], more: [h.bright, 0.0, 0.0, s.rim], how: [0.0, 0.0, 0.0, 2.0], ..Default::default() });
            }
            puts.push(Put {
                at: [s.x, s.y, s.z - s.sink, s.scale], cut: [f.x, f.y, f.w, f.h], foot: [f.foot.0, f.foot.1, if s.mirror { -1.0 } else { 1.0 }, if s.flat { s.turn } else { outlines.get(&i).copied().unwrap_or(s.shadow) }],
                tint: [s.tint[0], s.tint[1], s.tint[2], s.fade.min(1.0)], flash: s.flash, outline: s.outline, more: [s.glow, s.sink, s.sway, s.rim.clamp(0.0, 1.0)],
                how: [h.sheet.zmax, if s.veil { 1.0 + self.open.get(&place_of(s)).copied().unwrap_or(0.0) } else { -s.behind.clamp(0.0, 1.0) * if mine(s.x, s.y) { 2.0 } else { 1.0 } }, f32::from(s.layer), if s.flat { 1.0 + 0.4 * h.gloss.get(s.frame as usize).copied().unwrap_or(0.3) } else { 0.5 * h.bright }],
            });
            if s.flat { flats = puts.len() as u32 }
            match runs.last_mut() { Some(r) if r.0 == s.sheet.0 => r.2 = puts.len() as u32 - r.1, _ => runs.push((s.sheet.0, first, puts.len() as u32 - first)) }
        }
        (puts, runs, flats)
    }

    fn matter_of(&self, scene: &Scene, g: &Globals, bare: &[bool]) -> Vec<RawMatter> {
        let span = SIDE as f32 * g.grain;
        let near = |x: f32, y: f32, r: f32| x + r > g.field[0] && y + r > g.field[1] && x - r < g.field[0] + span && y - r < g.field[1] + span;
        let walls = scene.matter.iter().zip(bare).filter(|(m, _)| near(m.x, m.y, m.hx.hypot(m.hy))).flat_map(|(m, &b)| {
            let one = |half: f32, turn: f32| RawMatter { spot: [m.x, m.y, m.hx * half, m.hy * half], glow: [m.glow[0], m.glow[1], m.glow[2], f32::from(u8::from(m.round))], skin: [m.skin[0], m.skin[1], m.skin[2], m.height], turn: [turn.cos(), turn.sin(), if m.shade { 3.0 } else if b || thin(m) { 2.0 } else { 0.0 }, m.high] };
            if !m.shade { return [Some(one(1.0, m.turn)), None] }
            // Two squares over each other are nearly a circle.
            let of = |half: f32, turn: f32| Some(RawMatter { glow: [m.low, 0.0, 0.0, 0.0], ..one(half, turn) });
            if m.round { [of(0.78, m.turn), of(0.78, m.turn + PI / 4.0)] } else { [of(1.0, m.turn), None] }
        }).flatten();
        let people = scene.sprites.iter().filter(|s| s.shadow > 0.0 && !s.flat && s.fade > 0.5 && s.z < 0.5 && near(s.x, s.y, 1.0)).map(|s| {
            let f = self.sheet(s.sheet).frame(s.frame);
            let (r, tall) = ((f.w / PX * 0.12).clamp(0.1, 1.2) * s.scale, f.foot.1 / RISE * 0.92 * s.scale);
            RawMatter { spot: [s.x, s.y, r, r], glow: [0.0, 0.0, 0.0, 1.0], skin: [0.12, 0.11, 0.1, tall], turn: [1.0, 0.0, 1.0, tall] }
        });
        walls.chain(people).take(MOST_MATTER).collect()
    }

    fn globals_of(&self, scene: &Scene, w: u32, h: u32) -> Globals {
        let (sky, c) = (&scene.sky, &scene.camera);
        let t = scene.time;
        let time = (t % 3600.0) as f32;
        let (x, y) = if c.shake > 0.0 { let j = |k: f64| ((t * k).sin() + (t * k * 1.7 + 1.0).sin()) as f32 * 0.5 * c.shake; (c.x + j(61.0), c.y + j(53.0)) } else { (c.x, c.y) };
        let scale = h as f32 / TALL * c.zoom.max(0.1);
        let need = (w as f32 / scale / 80.0 + h as f32 / scale / 40.0) / 2.0 + 9.0;
        let grain = need / SIDE as f32;
        let snap = |v: f32| ((v - need / 2.0) / (grain * 8.0)).round() * grain * 8.0;
        let (sin, cos) = sky.key_from.sin_cos();
        let up = sky.key_height.clamp(0.12, 1.5);
        let long = (1.0 / up.tan()).min(2.8);
        let mut cam: [f32; 2] = project(x, y, 0.0).into();
        // Whole pixels, so that nothing swims while the camera moves.
        for v in &mut cam { *v = (*v * scale).round() / scale }
        let l = &self.last;
        let same = l.old_scale != 0.0;
        let gr = &sky.grade;
        let s = &scene.screen;
        let mut heat = [[0.0; 4]; 8];
        let mut g = Globals {
            size: [w as f32, h as f32], scale, time, cam, last: if same { l.cam } else { cam }, field: [snap(x), snap(y)], old_field: l.field, grain, old_grain: if l.grain > 0.0 { l.grain } else { grain }, old_scale: if same { l.scale } else { scale },
            inside: f32::from(u8::from(sky.inside)), map: if self.map.0 == 0 { [1e6; 2] } else { [self.map.0 as f32, self.map.1 as f32] }, wet: sky.wet.clamp(0.0, 1.0), haze: sky.haze,
            ambient: [sky.ambient[0], sky.ambient[1], sky.ambient[2], 0.0], key: [sky.key[0], sky.key[1], sky.key[2], sky.key_soft.clamp(0.05, 1.0)], sun: [cos * up.cos(), sin * up.cos(), up.sin(), scene.reveal.map_or(1.0, |r| r.radius.max(0.1))],
            slant: [-cos * long, -sin * long], wind: sky.wind, fog: [sky.fog[0], sky.fog[1], sky.fog[2], sky.fog_density],
            air: [sky.fog_height.max(0.3), sky.dust, if sky.inside { 0.0 } else { sky.rain }, if sky.inside { 0.0 } else { sky.ash }],
            reveal: scene.reveal.map_or([0.0; 4], |r| { let (a, b) = project(r.x, r.y, 0.9); [a, b, r.x + r.y, r.amount.clamp(0.0, 1.0)] }),
            film: [gr.exposure, gr.saturation, gr.contrast, gr.vignette], lift: [gr.lift[0], gr.lift[1], gr.lift[2], 0.0], gamma: [gr.gamma[0], gr.gamma[1], gr.gamma[2], s.hurt], gain: [gr.gain[0], gr.gain[1], gr.gain[2], s.fallen],
            screen: [s.cold, 0.0, s.dark, s.static_], more: [f32::from((self.quality.detail as u8).saturating_sub(STEPS[self.pace.step].1)), sky.flash, if sky.inside { 0.0 } else { sky.snow }, if self.quality.grain { gr.grain } else { 0.0 }], heat, store: [0.0; 4], roofs: sky.roofs,
        };
        for (h, m) in heat.iter_mut().zip(self.motes.heat.iter()) { let (px, py) = pixel(&g, m[0], m[1], m[2]); *h = [px, py, m[3] * PX * scale, 0.8] }
        g.heat = heat;
        let wrapped = |v: f32, long: u32| ((v * scale).round() as i64).rem_euclid(i64::from(long)) as f32;
        g.store = [wrapped(g.cam[0], w), wrapped(g.cam[1], h), 0.0, 0.0];
        g
    }

    /// Draws a scene and the interface over it.
    pub fn draw(&mut self, scene: &Scene, interface: Option<&InterfaceFrame>) {
        self.pace();
        // A decoded sheet takes 80 MB, so the next one comes when this one is nearly sent.
        if self.uploads.len() < 2 && let Some((goal, done)) = self.loader.next() { self.arrived(goal, done) }
        self.send(SLICE);
        self.queue.write_buffer(&self.stuffs, 0, bytemuck::cast_slice(&self.stuff));
        let shown = self.window.as_mut().and_then(|w| w.next.take().or_else(|| w.fetch(&self.device)));
        if self.window.is_none() && self.paper.as_ref().is_none_or(|p| (p.width(), p.height()) != self.size) {
            self.paper = Some(self.device.create_texture(&TextureDescriptor { label: Some("paper"), size: Extent3d { width: self.size.0, height: self.size.1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2, format: self.format, usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC, view_formats: &[], texture_binding_view_dimension: None }));
        }
        let target = match (&shown, &self.paper) { (Some(t), _) => view(&t.texture), (None, Some(p)) if self.window.is_none() => view(p), _ => {
            // Bursts and textures are not lost with a picture that cannot be shown.
            self.motes.gather(scene, &self.view(&scene.camera));
            if let Some(f) = interface { self.face.take(&self.device, &self.queue, &f.textures); self.face.forget(&f.textures) }
            return
        } };

        // Before the first world there is only the interface, and time to make the pipelines one by one.
        if self.map.0 == 0 && scene.sprites.is_empty() && scene.marks.is_empty() && scene.emitters.is_empty() && scene.bursts.is_empty() && scene.beams.is_empty() {
            let mut coder = self.device.create_command_encoder(&CommandEncoderDescriptor::default());
            coder.begin_render_pass(&RenderPassDescriptor { label: Some("nothing"), color_attachments: &[Some(RenderPassColorAttachment { view: &target, depth_slice: None, resolve_target: None, ops: Operations { load: LoadOp::Clear(Color::BLACK), store: StoreOp::Store } })], ..Default::default() });
            if let Some(f) = interface { self.face.paint(&self.device, &self.queue, &mut coder, &target, self.size, f) }
            let sent = self.queue.submit([coder.finish()]);
            self.hand_over(shown, sent);
            self.pipes.prepare(1);
            return
        }
        self.pipes.prepare(usize::MAX);

        let k = self.inner_scale(scene.camera.zoom);
        let inner = ((self.size.0 as f32 * k).round() as u32, (self.size.1 as f32 * k).round() as u32);
        self.fit(inner.0, inner.1);
        let window = self.view(&scene.camera);
        self.motes.gather(scene, &window);
        let mut g = self.globals_of(scene, inner.0, inner.1);
        let lamps = self.lamps_of(scene, &g);
        g.lift[3] = lamps.len() as f32;
        self.open_up(scene);
        let unseen = self.unseen(&g);
        let many = [inner.0.div_ceil(TILE), inner.1.div_ceil(TILE)];
        let detail = usize::from((self.quality.detail as u8).saturating_sub(STEPS[self.pace.step].1));
        let (lists, over) = Self::tiles_of(&lamps, &g, many[0], many[1], [5, 10, 16][detail]);
        g.screen[1] = f32::from(over);
        let outlines = self.outlines(scene, &g);
        let (puts, runs, flats) = self.puts_of(scene, &window, &outlines);
        let matter = self.matter_of(scene, &g, &outlines.1);
        let mut motes = std::mem::take(&mut self.motes.list);
        if self.quality.motes < 1.0 { let q = self.quality.motes; motes.retain(|m| m.how[0] == 2.0 || hash((m.how[2] * 1e6) as u32, 3) < q) }
        motes.truncate(MOST_MOTES);
        let marks: Vec<RawMark> = scene.marks.iter().take(MOST_MARKS).map(|m| {
            let (r, shape) = match m.shape { Shape::Circle { radius } => (radius, [0.0, radius, 0.0, 0.0]), Shape::Ring { radius } => (radius, [1.0, radius, 0.0, 0.0]), Shape::Cone { radius, aim, spread } => (radius, [2.0, radius, spread, aim]), Shape::Line { length, width, aim } => (length, [3.0, length, width, aim]) };
            RawMark { spot: [m.x, m.y, 0.01, r], shape, tone: [m.color[0], m.color[1], m.color[2], m.fade], how: [m.fill, f32::from(scene.reveal.is_some_and(|r| (r.x - m.x).hypot(r.y - m.y) < 0.1)), 0.0, 0.0] }
        }).collect();

        let v = self.views.as_ref().expect("fitted above");
        let q = &self.queue;
        q.write_buffer(&self.globals, 0, bytemuck::bytes_of(&g));
        if !lamps.is_empty() { q.write_buffer(&self.lamps, 0, bytemuck::cast_slice(&lamps)) }
        q.write_buffer(&self.puts, 0, bytemuck::cast_slice(&puts));
        q.write_buffer(&self.matters, 0, bytemuck::cast_slice(&matter));
        q.write_buffer(&self.motes_, 0, bytemuck::cast_slice(&motes));
        q.write_buffer(&self.marks, 0, bytemuck::cast_slice(&marks));
        q.write_buffer(self.turns.last().expect("made at the start"), 0, bytemuck::cast_slice(&[inner.0 as f32 / self.size.0 as f32, inner.1 as f32 / self.size.1 as f32, 0.0, 0.0]));
        write(q, &v.tiles, 0, 0, [0, 0], [many[0], many[1] * 3], bytemuck::cast_slice(&lists));

        if !lamps.is_empty() {
            let blocks: Vec<Block> = matter.iter().filter(|m| m.skin[3] > 0.15 && m.turn[2] < 2.5).map(|m| Block { at: [m.spot[0], m.spot[1]], half: if m.turn[2] > 1.5 { [m.spot[2] * 0.5, m.spot[3] * 0.5] } else { [m.spot[2], m.spot[3]] }, turn: [m.turn[0], m.turn[1]], round: m.glow[3] > 0.5 || m.turn[2] > 1.5, height: m.skin[3] }).collect();
            let (mut rows, mut one) = (vec![[0f32; 4]; lamps.len() * ROW], vec![[0f32; 4]; ROW]);
            for (l, row) in lamps.iter().zip(rows.as_chunks_mut::<ROW>().0) { if l.tint[3] > 0.0 { crate::rows::fill(l.spot, &blocks, &mut one); crate::rows::pack(&one, row) } }
            write(q, &self.rows, 0, 0, [0, 0], [ROW as u32, lamps.len() as u32], bytemuck::cast_slice(&rows));
        }
        let rows_view = view(&self.rows);

        let p = &self.pipes;
        let (new, old) = (&self.light[self.odd], &self.light[1 - self.odd]);
        let (lit, before) = (&v.lit[self.odd], &v.lit[1 - self.odd]);
        const NONE: usize = usize::MAX;
        let flake = |k: usize| JUMPS.len() + LEVELS + k;
        let group = |pipe: &Pipe, turn: usize, own: &[(u32, &TextureView)]| {
            let entries: Vec<BindGroupEntry> = pipe.reads.iter().map(|&binding| BindGroupEntry { binding, resource: match binding {
                0 => self.globals.as_entire_binding(), 1 => self.turns[turn].as_entire_binding(), 4 => self.lamps.as_entire_binding(), 20 => self.stuffs.as_entire_binding(),
                2 => BindingResource::Sampler(&self.smooth), 3 => BindingResource::Sampler(&self.again),
                _ => BindingResource::TextureView(own.iter().find(|o| o.0 == binding).map_or_else(|| match binding {
                    5 => &self.noises, 6 => &self.matter[0], 7 => &self.matter[1], 9 => &self.far, 11 => new, 12 => &v.albedo, 13 => &v.slope, 14 => &v.place, 15 => &v.tiles_view, 16 => &rows_view, 17 => &self.shade, 18 => &v.haze, 28 => &v.calm,
                    26 => &v.soil[0], 27 => &v.soil[1], 21 => &self.cells.0, 22 => &self.soil_views[0], 23 => &self.soil_views[1], 25 => &v.bloom[0], _ => unreachable!("binding {binding} is given by its pass"),
                }, |o| o.1)),
            } }).collect();
            self.device.create_bind_group(&BindGroupDescriptor { label: None, layout: &pipe.group, entries: &entries })
        };
        let mut coder = self.device.create_command_encoder(&CommandEncoderDescriptor::default());
        let watch = self.watch.as_ref().map(|w| (&w.set, std::cell::RefCell::new(Vec::<&'static str>::new())));
        let begin = |coder: &mut CommandEncoder, name: &'static str, targets: &[&TextureView], keep: bool, depth: Option<&TextureView>| -> RenderPass<'static> {
            let color: Vec<_> = targets.iter().map(|&view| Some(RenderPassColorAttachment { view, depth_slice: None, resolve_target: None, ops: Operations { load: if keep { LoadOp::Load } else { LoadOp::Clear(Color::TRANSPARENT) }, store: StoreOp::Store } })).collect();
            coder.begin_render_pass(&RenderPassDescriptor { label: Some(name), color_attachments: &color, depth_stencil_attachment: depth.map(|view| RenderPassDepthStencilAttachment { view, depth_ops: Some(Operations { load: LoadOp::Clear(1.0), store: StoreOp::Discard }), stencil_ops: None }),
                timestamp_writes: watch.as_ref().and_then(|(set, names)| { let mut names = names.borrow_mut(); let i = names.len() as u32 * 2; if i + 2 > MOST_PASSES * 2 { return None } names.push(name); Some(RenderPassTimestampWrites { query_set: set, beginning_of_pass_write_index: Some(i), end_of_pass_write_index: Some(i + 1) }) }), ..Default::default() }).forget_lifetime()
        };
        let full = |coder: &mut CommandEncoder, pipe: &Pipe, turn: usize, own: &[(u32, &TextureView)], to: &TextureView, keep: bool| {
            let g = group(pipe, turn, own);
            let mut pass = begin(coder, pipe.name, &[to], keep, None);
            pass.set_pipeline(pipe.get()); pass.set_bind_group(0, &g, &[]); pass.draw(0..3, 0..1);
        };

        {
            let g = group(&p.matter, NONE, &[]);
            let mut pass = begin(&mut coder, "matter", &[&self.matter[0], &self.matter[1]], false, None);
            if !matter.is_empty() { pass.set_pipeline(p.matter.get()); pass.set_bind_group(0, &g, &[]); pass.set_vertex_buffer(0, self.matters.slice(..)); pass.draw(0..4, 0..matter.len() as u32) }
        }
        full(&mut coder, &p.seed, NONE, &[], &self.seeds[0], false);
        for i in 0..JUMPS.len() { full(&mut coder, &p.jump, i, &[(8, &self.seeds[i % 2])], &self.seeds[1 - i % 2], false) }
        full(&mut coder, &p.far, NONE, &[(8, &self.seeds[JUMPS.len() % 2])], &self.far, false);
        for level in (0..LEVELS).rev() { full(&mut coder, &p.cascade, JUMPS.len() + level, &[(10, &self.cascades[1 - level % 2]), (11, old)], if level == 0 { new } else { &self.cascades[level % 2] }, false) }
        let of = |id: u32| self.held.get(&id).and_then(|h| h.group.as_ref()).expect("only ready sheets are drawn");
        let step = size_of::<Put>() as u64;
        {
            let (a, b) = (group(&p.box_, NONE, &[]), group(&p.dark, NONE, &[]));
            let mut pass = begin(&mut coder, "shade", &[&self.shade], false, None);
            if !matter.is_empty() { pass.set_pipeline(p.box_.get()); pass.set_bind_group(0, &a, &[]); pass.set_vertex_buffer(0, self.matters.slice(..)); pass.draw(0..30, 0..matter.len() as u32) }
            pass.set_pipeline(p.dark.get()); pass.set_bind_group(0, &b, &[]);
            for &(id, first, n) in &runs { if (first..first + n).any(|i| puts[i as usize].how[3] < 0.5 && puts[i as usize].foot[3] > 0.0) { pass.set_bind_group(1, of(id), &[]); pass.set_vertex_buffer(0, self.puts.slice(u64::from(first) * step..)); pass.draw(0..4, 0..n) } }
        }
        if !unseen.is_empty() {
            let g = group(&p.soil, NONE, &[]);
            let mut pass = begin(&mut coder, "soil_f", &[&v.soil[0], &v.soil[1]], true, None);
            pass.set_pipeline(p.soil.get()); pass.set_bind_group(0, &g, &[]);
            for [x, y, w, h] in unseen { pass.set_scissor_rect(x, y, w, h); pass.draw(0..3, 0..1) }
        }
        {
            let (a, b) = (group(&p.ground, NONE, &[]), group(&p.sprite, NONE, &[(19, before)]));
            let mut pass = begin(&mut coder, "shape", &[&v.albedo, &v.slope, &v.place], false, Some(&v.depth));
            pass.set_pipeline(p.ground.get()); pass.set_bind_group(0, &a, &[]); pass.draw(0..3, 0..1);
            pass.set_pipeline(p.sprite.get()); pass.set_bind_group(0, &b, &[]);
            for &(id, first, n) in &runs { pass.set_bind_group(1, of(id), &[]); pass.set_vertex_buffer(0, self.puts.slice(u64::from(first) * step..)); pass.draw(0..4, 0..n) }
        }
        full(&mut coder, &p.haze, flake(4), &[], &v.haze, false);
        full(&mut coder, &p.mirror, NONE, &[(19, before)], &v.calm, false);
        full(&mut coder, &p.light, NONE, &[], lit, false);
        {
            let groups = [group(&p.mark, NONE, &[]), group(&p.behind, NONE, &[(19, before)]), group(&p.mote, NONE, &[]), group(&p.rain, NONE, &[]), group(&p.ghost, NONE, &[(19, before)])];
            let flakes: Vec<_> = (0..4).map(|i| group(&p.flake, flake(i), &[])).collect();
            let mut pass = begin(&mut coder, "over", &[lit], true, None);
            if !marks.is_empty() { pass.set_pipeline(p.mark.get()); pass.set_bind_group(0, &groups[0], &[]); pass.set_vertex_buffer(0, self.marks.slice(..)); pass.draw(0..4, 0..marks.len() as u32) }
            let some = |pass: &mut RenderPass, wanted: &dyn Fn(&Put) -> bool| {
                let mut now = u32::MAX;
                for &(id, first, n) in &runs { for i in first.max(flats)..first + n {
                    let s = &puts[i as usize];
                    if s.how[3] > 0.5 || !wanted(s) { continue }
                    if now != id { pass.set_bind_group(1, of(id), &[]); now = id }
                    pass.set_vertex_buffer(0, self.puts.slice(u64::from(i) * step..)); pass.draw(0..4, 0..1);
                } }
            };
            pass.set_pipeline(p.ghost.get()); pass.set_bind_group(0, &groups[4], &[]);
            some(&mut pass, &|s| s.how[1] > 0.5 && (s.tint[3] < 0.995 || s.how[1] > 1.0));
            pass.set_pipeline(p.behind.get()); pass.set_bind_group(0, &groups[1], &[]);
            some(&mut pass, &|s| s.how[1] < 0.0);
            if !motes.is_empty() { pass.set_pipeline(p.mote.get()); pass.set_bind_group(0, &groups[2], &[]); pass.set_vertex_buffer(0, self.motes_.slice(..)); pass.draw(0..4, 0..motes.len() as u32) }
            let wide = (window.w / window.scale() / 2448.0 * (window.h / window.scale() / 1530.0)).clamp(0.4, 2.5) * self.quality.motes;
            let sky = &scene.sky;
            if sky.rain > 0.0 && !sky.inside { pass.set_pipeline(p.rain.get()); pass.set_bind_group(0, &groups[3], &[]); pass.draw(0..4, 0..(sky.rain * 1500.0 * wide) as u32 * 2) }
            pass.set_pipeline(p.flake.get());
            for (i, (much, n)) in [(if sky.inside { 0.0 } else { sky.ash }, 1100.0), (if sky.inside { 0.0 } else { sky.snow }, 1500.0), (sky.dust, 420.0), (sky.spores, 520.0)].into_iter().enumerate() { let n = (much * n * wide) as u32; if n > 0 { pass.set_bind_group(0, &flakes[i], &[]); pass.draw(0..4, 0..n) } }
        }
        full(&mut coder, &p.first, NONE, &[(19, lit)], &v.bloom[0], false);
        for i in 1..BLOOMS { full(&mut coder, &p.down, NONE, &[(25, &v.bloom[i - 1])], &v.bloom[i], false) }
        for i in (1..BLOOMS).rev() { full(&mut coder, &p.up, NONE, &[(25, &v.bloom[i])], &v.bloom[i - 1], true) }
        if inner == self.size { full(&mut coder, &p.film_shown, NONE, &[(19, lit)], &target, false) }
        else { full(&mut coder, &p.film, NONE, &[(19, lit)], &v.film, false); full(&mut coder, &p.grow, self.turns.len() - 1, &[(24, &v.film)], &target, false) }
        if let Some(f) = interface { self.face.paint(&self.device, &self.queue, &mut coder, &target, self.size, f) }
        let names = watch.map(|w| w.1.into_inner());
        if let (Some(w), Some(names)) = (&mut self.watch, names) { coder.resolve_query_set(&w.set, 0..names.len() as u32 * 2, &w.out, 0); w.names = names }
        let sent = self.queue.submit([coder.finish()]);
        self.hand_over(shown, sent);
        self.motes.list = motes;
        self.last = g;
        self.odd = 1 - self.odd;
    }

    /// Starts to measure the passes, where the GPU can. `times` reads the last picture.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn measure(&mut self) {
        if !self.device.features().contains(Features::TIMESTAMP_QUERY) { return }
        let set = self.device.create_query_set(&QuerySetDescriptor { label: None, ty: QueryType::Timestamp, count: MOST_PASSES * 2 });
        self.watch = Some(Watch { set, names: vec![], out: self.device.create_buffer(&BufferDescriptor { label: None, size: u64::from(MOST_PASSES) * 16, usage: BufferUsages::QUERY_RESOLVE | BufferUsages::COPY_SRC, mapped_at_creation: false }) });
    }
    /// When each pass of the last picture began and ended, in milliseconds from the first.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn timeline(&self) -> Vec<(&'static str, f32, f32)> {
        let Some(w) = &self.watch else { return vec![] };
        let back = self.device.create_buffer(&BufferDescriptor { label: None, size: w.out.size(), usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false });
        let mut coder = self.device.create_command_encoder(&CommandEncoderDescriptor::default());
        coder.copy_buffer_to_buffer(&w.out, 0, &back, 0, w.out.size());
        self.queue.submit([coder.finish()]);
        back.slice(..).map_async(MapMode::Read, |r| r.expect("the times come back"));
        self.wait();
        let bytes = back.slice(..).get_mapped_range().expect("mapped").to_vec();
        let at: Vec<u64> = bytes.as_chunks::<8>().0.iter().map(|b| u64::from_le_bytes(*b)).collect();
        let ms = |i: usize| at[i].saturating_sub(at[0]) as f32 * self.queue.get_timestamp_period() / 1e6;
        w.names.iter().enumerate().map(|(i, name)| (*name, ms(i * 2), ms(i * 2 + 1))).collect()
    }
    /// Milliseconds of each kind of pass in the last picture.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn times(&self) -> Vec<(&'static str, f32)> {
        let mut all: Vec<(&'static str, f32)> = vec![];
        let mut last = 0.0f32;
        // Passes overlap on the GPU, so each one counts from the end of the one before.
        // The end of `shape` is sometimes given to a pass before it, so the three count as one.
        for (name, _, end) in self.timeline() { let name = if matches!(name, "cascade_f" | "shade") { "shape" } else { name }; let ms = (end - last).max(0.0); match all.iter_mut().find(|a| a.0 == name) { Some(a) => a.1 += ms, None => all.push((name, ms)) } last = last.max(end); }
        all
    }

    /// The last picture of a painter without a surface.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn read(&self) -> Pixels {
        let Some(t) = &self.paper else { return Pixels::default() };
        let (w, h) = (t.width(), t.height());
        let row = (w * 4).next_multiple_of(256);
        let buffer = self.device.create_buffer(&BufferDescriptor { label: None, size: u64::from(row) * u64::from(h), usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ, mapped_at_creation: false });
        let mut coder = self.device.create_command_encoder(&CommandEncoderDescriptor::default());
        coder.copy_texture_to_buffer(t.as_image_copy(), TexelCopyBufferInfo { buffer: &buffer, layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(row), rows_per_image: None } }, t.size());
        self.queue.submit([coder.finish()]);
        buffer.slice(..).map_async(MapMode::Read, |r| r.expect("the picture comes back"));
        self.wait();
        let bytes = buffer.slice(..).get_mapped_range().expect("mapped");
        let mut px = Vec::with_capacity(w as usize * h as usize * 4);
        for r in bytes.chunks(row as usize) { px.extend_from_slice(&r[..w as usize * 4]) }
        for p in px.as_chunks_mut::<4>().0 { p[3] = 255 }
        Pixels { w, h, px }
    }
    fn hand_over(&mut self, shown: Option<wgpu::SurfaceTexture>, sent: Option<wgpu::SubmissionIndex>) {
        if let Some(t) = shown { self.queue.present(t) }
        if let Some(w) = &mut self.window { w.sent = [w.sent[1].take(), sent] }
    }

    /// Whether at most the last picture is still in work. Never waits.
    #[cfg(target_os = "macos")]
    pub fn free(&mut self) -> bool {
        let Some(sent) = self.window.as_ref().and_then(|w| w.sent[0].clone()) else { return true };
        let done = self.device.poll(PollType::Wait { submission_index: Some(sent), timeout: Some(std::time::Duration::ZERO) }).is_ok();
        if done && let Some(w) = &mut self.window { w.sent[0] = None }
        done
    }

    /// Waits until only the last picture is still in work and the screen takes another. Whoever reads the pointer after this shows it sooner than after a queue of three.
    #[cfg(not(any(target_arch = "wasm32", target_os = "macos")))]
    pub fn wait_for_screen(&mut self) {
        let Some(w) = &mut self.window else { return };
        if let Some(sent) = w.sent[0].take() { let _ = self.device.poll(PollType::Wait { submission_index: Some(sent), timeout: Some(std::time::Duration::from_millis(100)) }); }
        if w.next.is_none() { w.next = w.fetch(&self.device) }
    }

    #[cfg(not(target_arch = "wasm32"))]
    pub fn wait(&self) { self.device.poll(PollType::wait_indefinitely()).expect("the GPU finishes"); }
}

/// A trunk or a post. Its square is wider than what stands there, so it casts no outline.
fn thin(m: &Matter) -> bool { let wide = 2.0 * m.hx.max(m.hy); wide < 0.65 || m.height > 2.65 * wide }
/// How much of a lamp comes to a point of the ground, as in the shaders.
fn reach(l: &RawLamp, x: f32, y: f32) -> f32 {
    let (dx, dy) = (x - l.spot[0], y - l.spot[1]);
    let q = (dx * dx + dy * dy + l.spot[2] * l.spot[2]) / (l.spot[3] * l.spot[3]);
    if q >= 1.0 { return 0.0 }
    let a = (1.0 - q).powi(2) / (0.3 + 8.0 * q);
    if l.aim[2] <= -1.5 { return a }
    let (from, to) = (l.aim[2] - 0.02, l.aim[2] + (1.0 - l.aim[2]) * 0.45);
    let t = (((dx * l.aim[0] + dy * l.aim[1]) / dx.hypot(dy).max(0.05) - from) / (to - from)).clamp(0.0, 1.0);
    a * t * t * (3.0 - 2.0 * t) * 1.5
}
/// What tells one standing thing from another.
fn place_of(s: &Sprite) -> [u32; 3] { [s.sheet.0, s.x.to_bits(), s.y.to_bits()] }
fn pixel(g: &Globals, x: f32, y: f32, z: f32) -> (f32, f32) { let (a, b) = project(x, y, z); ((a - g.cam[0]) * g.scale + g.size[0] / 2.0, (b - g.cam[1]) * g.scale + g.size[1] / 2.0) }


#[cfg(test)]
mod tests {
    use super::*;

    /// The shaders are written once. Each system reads them in its own language.
    #[test]
    fn shaders_reach_every_system() {
        use naga::back::{glsl, hlsl, msl, spv};
        // Browsers refuse `a || b && c` without parentheses, naga does not.
        let mut open = vec![(false, false)];
        for (n, line) in SHADERS.lines().enumerate() {
            let line = line.split("//").next().unwrap_or("");
            for k in 0..line.len() {
                match line.as_bytes()[k] { b'(' | b'{' => open.push((false, false)), b')' | b'}' => { open.pop(); } b';' | b',' => { if let Some(o) = open.last_mut() { *o = (false, false) } } _ => {} }
                if let Some(o) = open.last_mut() { if line[k..].starts_with("&&") { o.0 = true } else if line[k..].starts_with("||") { o.1 = true } assert!(!(o.0 && o.1), "line {}: {line}", n + 1) }
            }
        }
        let module = naga::front::wgsl::parse_str(SHADERS).unwrap_or_else(|e| panic!("{}", e.emit_to_string(SHADERS)));
        let info = naga::valid::Validator::new(naga::valid::ValidationFlags::all(), naga::valid::Capabilities::empty()).validate(&module).unwrap_or_else(|e| panic!("{}", e.emit_to_string(SHADERS)));
        let (how, stage) = (hlsl::Options::default(), hlsl::PipelineOptions::default());
        let mut directx = String::new();
        hlsl::Writer::new(&mut directx, &how, &stage).write(&module, &info, None).expect("HLSL for DirectX 12");
        assert!(directx.contains("SV_Target"));
        msl::write_string(&module, &info, &msl::Options { lang_version: (2, 1), ..Default::default() }, &msl::PipelineOptions::default()).expect("MSL for Metal");
        spv::write_vec(&module, &info, &spv::Options::default(), None).expect("SPIR-V for Vulkan");
        for entry in &module.entry_points {
            let stage = glsl::PipelineOptions { shader_stage: entry.stage, entry_point: entry.name.clone(), multiview: None };
            let how = glsl::Options { version: glsl::Version::new_gles(300), ..glsl::Options::default() };
            let mut text = String::new();
            glsl::Writer::new(&mut text, &module, &info, &how, &stage, naga::proc::BoundsCheckPolicies::default()).and_then(|mut w| w.write()).unwrap_or_else(|e| panic!("GLSL for WebGL 2, {}: {e}", entry.name));
        }
    }

    #[test]
    fn the_size_follows_the_pace() {
        let run = |p: &mut Pace, n: u32, took: &dyn Fn(f32, u32) -> f32| for i in 0..n { let t = took(STEPS[p.step].0, i); p.see(t) };
        let mut p = Pace::default();
        run(&mut p, 600, &|_, i| if i % 20 == 0 { 0.2 } else { 0.0166 });
        assert_eq!(p.step, 0, "single late pictures change nothing");
        run(&mut p, 1200, &|s, _| 0.034 * s * s);
        assert_eq!(STEPS[p.step].0, 0.75, "it stops where pictures come in time");
        run(&mut p, 60 * 120, &|_, _| 0.012);
        assert_eq!(p.step, 0, "it climbs back");
        run(&mut p, 600, &|_, _| 0.0333);
        assert_eq!(p.step, 0, "a slow screen is no reason for a small picture");
    }

    /// An upright board as a sheet, with a frame for all of it and one for a narrow strip.
    fn plank(p: &mut Painter, name: &str, w: u32, h: u32) -> SheetId {
        let (color, relief, about) = board(w, h);
        p.add_sheet(name, color, relief, &about).expect("a sheet")
    }
    fn board(w: u32, h: u32) -> (Vec<u8>, Vec<u8>, String) {
        let mut color = vec![];
        image_webp::WebPEncoder::new(&mut color).encode(&[200, 160, 120, 255].repeat((w * h) as usize), w, h, image_webp::ColorType::Rgba8).expect("encodes");
        let mut relief = vec![];
        let (a, b) = (w / 2, h / 2);
        let planes: Vec<u8> = (0..a * b * 4).flat_map(|i| { let (plane, row) = (i / (a * b), i / a % b); let v = match plane { 0 | 1 => 217, 2 => (255 - row * 256 / b) as u8, _ => 0 }; [v; 3] }).collect();
        image_webp::WebPEncoder::new(&mut relief).encode(&planes, a, b * 4, image_webp::ColorType::Rgb8).expect("encodes");
        let about = format!(r#"{{"size":[{w},{h}],"zmax":{},"frames":[[0,0,{w},{h},{a},{}],[0,0,12,{h},6,{}]],"names":{{"all":0,"strip":1}}}}"#, h as f32 / RISE, h - 1, h - 1);
        (color, relief, about)
    }

    #[test]
    fn a_relief_may_come_later() {
        let Ok(mut p) = pollster::block_on(Painter::new(&Instance::new(InstanceDescriptor::new_without_display_handle()), None, 64, 64)) else { eprintln!("no GPU here"); return };
        let (color, relief, about) = board(120, 240);
        let id = p.add_sheet("late", color.clone(), vec![], &about).expect("a sheet");
        p.finish_loading();
        let tall = |p: &Painter, y: f32| p.held[&id.0].mask.high(60.0, y).expect("there");
        assert!(p.ready(id) && tall(&p, 4.0) > 0.9 && tall(&p, 230.0) < 0.1, "it stands upright without one: {} {}", tall(&p, 4.0), tall(&p, 230.0));
        let before = p.held[&id.0].relief.clone();
        p.add_relief(id, relief.clone());
        assert!(p.ready(id), "it stays while the relief is on its way");
        p.finish_loading();
        assert!(p.ready(id) && p.held[&id.0].relief != before && tall(&p, 4.0) > 0.9);
        let both = p.add_sheet("both", color, vec![], &about).expect("a sheet");
        p.add_relief(both, relief);
        p.finish_loading();
        assert!(p.ready(both), "whichever comes first");
        assert!(p.complaints().is_empty());
    }

    #[test]
    fn what_hides_somebody_opens() {
        let instance = Instance::new(InstanceDescriptor::new_without_display_handle());
        let Ok(mut p) = pollster::block_on(Painter::new(&instance, None, 480, 480)) else { eprintln!("no GPU here"); return };
        let wall = plank(&mut p, "wall", 128, 256);
        p.set_ground(vec![Material::named("concrete_wet", vec![], vec![])], 24, 24, &[0; 24 * 24]).expect("a ground");
        p.finish_loading();
        p.quality = Quality { auto: false, ..Quality::default() };
        let mut look = |sprite: Option<Sprite>| {
            let mut s = Scene { camera: Camera { x: 12.0, y: 12.0, zoom: 3.0, ..Camera::default() }, ..Scene::default() };
            s.sky.ambient = [0.5; 3];
            s.sprites.extend(sprite);
            s.reveal = Some(Reveal { x: 12.0, y: 12.0, radius: 2.2, amount: 1.0 });
            for _ in 0..5 { p.draw(&s, None); s.time += 0.1 }
            let (x, y) = p.view(&s.camera).to_screen(12.0, 12.0, 1.2);
            let shot = p.read();
            let k = (y as u32 * shot.w + x as u32) as usize * 4;
            (p.open.values().copied().fold(0.0, f32::max), i32::from(shot.px[k]))
        };
        let (_, ground) = look(None);
        let (open, seen) = look(Some(Sprite::at(wall, 0, 12.9, 12.9)));
        assert_eq!(open, 1.0, "a wall before somebody opens");
        let (shut, solid) = look(Some(Sprite { veil: false, ..Sprite::at(wall, 0, 12.9, 12.9) }));
        assert_eq!(shut, 0.0);
        assert!((solid - ground).abs() > 20 && (seen - ground).abs() < (solid - ground).abs() / 2, "one looks through it: {ground}, {seen}, {solid}");
        assert_eq!(look(Some(Sprite::at(wall, 0, 11.0, 11.0))).0, 0.0, "a wall behind somebody stays");
        assert_eq!(look(Some(Sprite::at(wall, 1, 12.9, 12.9))).0, 0.0, "a post hides nobody");
        let (_, half) = look(Some(Sprite { fade: 0.5, ..Sprite::at(wall, 0, 11.0, 11.0) }));
        let (_, whole) = look(Some(Sprite::at(wall, 0, 11.0, 11.0)));
        assert!((half - ground).abs() > 8 && (half - ground).abs() < (whole - ground).abs(), "what fades lies thinly over the ground: {ground}, {half}, {whole}");
    }

    #[test]
    fn the_sun_throws_the_outline_of_what_stands_on_a_post() {
        let instance = Instance::new(InstanceDescriptor::new_without_display_handle());
        let Ok(mut p) = pollster::block_on(Painter::new(&instance, None, 480, 480)) else { eprintln!("no GPU here"); return };
        let board = plank(&mut p, "board", 256, 256);
        p.set_ground(vec![Material::named("concrete_wet", vec![], vec![])], 24, 24, &[0; 24 * 24]).expect("a ground");
        p.finish_loading();
        let mut s = Scene { camera: Camera { x: 12.0, y: 12.0, zoom: 1.0, ..Camera::default() }, ..Scene::default() };
        s.sky.key_soft = 0.45;
        s.sprites.push(Sprite::at(board, 0, 12.0, 12.0));
        let mut how = |matter: Vec<Matter>, soft: f32| {
            (s.matter, s.sky.key_soft) = (matter, soft);
            let (of, bare) = p.outlines(&s, &p.globals_of(&s, 480, 480));
            (of.get(&0).copied(), bare)
        };
        assert_eq!(how(vec![], 0.45), (Some(2.0), vec![]), "nothing stands in the way of a mirror on a post");
        assert_eq!(how(vec![Matter::post(12.0, 12.0, 0.15, 3.0), Matter::wall(18.0, 18.0, 20.0, 20.0, 3.0)], 0.45), (Some(2.0), vec![true, false]));
        assert_eq!(how(vec![Matter::wall(10.6, 11.9, 10.9, 12.1, 1.0), Matter::wall(13.1, 11.9, 13.4, 12.1, 1.0)], 0.45), (Some(3.0), vec![true; 2]), "a sign on two posts stays along its line");
        assert_eq!(how(vec![Matter::wall(11.0, 11.0, 13.0, 13.0, 2.5)], 0.45), (None, vec![false]), "a house is a box");
        assert_eq!(how(vec![Matter::post(12.0, 12.0, 0.15, 3.0)], 0.75), (None, vec![false]), "the moon changes nothing");
    }

    /// The store of soil wraps around: after a walk the ground is the same as for somebody who was there from the start.
    #[test]
    fn the_ground_is_the_same_after_a_walk() {
        let instance = Instance::new(InstanceDescriptor::new_without_display_handle());
        let look = |walk: &[(f32, f32)]| {
            let mut p = pollster::block_on(Painter::new(&instance, None, 480, 300)).ok()?;
            p.set_ground(vec![Material::named("mud", vec![], vec![]), Material::named("sand", vec![], vec![]), Material::named("water", vec![], vec![])], 64, 64, &(0..64 * 64).map(|i| ((i % 64 / 3 + i / 64 / 5) % 7 / 3) as u8).collect::<Vec<_>>()).expect("a ground");
            p.finish_loading();
            p.quality = Quality { auto: false, grain: false, ..Quality::default() };
            let mut s = Scene { sky: Sky { ambient: [0.5; 3], wet: 0.4, ..Sky::default() }, ..Scene::default() };
            for &(x, y) in walk { s.camera = Camera { x, y, zoom: 1.0, shake: 0.0 }; p.draw(&s, None) }
            for _ in 0..12 { p.draw(&s, None) }
            Some(p.read().px)
        };
        let to = (31.3, 28.9);
        let Some(there) = look(&[to]) else { eprintln!("no GPU here"); return };
        let came = look(&[(26.0, 33.0), (26.4, 33.1), (27.9, 32.0), (29.0, 27.5), (33.1, 27.7), (32.0, 29.5), to]).expect("the same GPU");
        let far = there.iter().zip(&came).map(|(a, b)| a.abs_diff(*b)).max();
        assert!(far <= Some(2), "{far:?}");
        assert!(there.iter().step_by(4).max() > there.iter().step_by(4).min().map(|v| v + 20).as_ref(), "there is something to see");
    }

    #[test]
    fn what_a_tile_leaves_out_is_weak_and_not_lost() {
        let mut g = Globals::default();
        (g.size, g.scale) = ([640.0, 640.0], 1.0);
        let lamps: Vec<RawLamp> = (0..40).map(|i| RawLamp { spot: [(i % 8) as f32 * 0.7 - 2.5, (i / 8) as f32 * 0.9 - 2.0, 2.0, 6.0], tint: [1.0, 0.6, 0.3, 1.0], aim: [1.0, 0.0, -2.0, 1.0] }).collect();
        let (lists, over) = Painter::tiles_of(&lamps, &g, 10, 10, 16);
        assert!(over && lists.len() == 1200);
        for (x, y) in [(300.0f32, 300.0f32), (321.0, 340.0), (100.0, 200.0), (500.0, 630.0)] {
            let tile = (y / 64.0) as usize * 10 + (x / 64.0) as usize;
            let kept: Vec<u8> = lists[tile * 4..][..4].iter().flat_map(|v| v.to_le_bytes()).collect();
            let least = f32::from_bits(lists[400 + tile * 4 + 3]);
            let (u, v) = unproject(x - 320.0, y - 320.0, 0.0);
            for (i, l) in lamps.iter().enumerate() { assert!(kept.contains(&(i as u8)) || reach(l, u, v) <= least, "lamp {i} would end at a border") }
        }
        assert!(f32::from_bits(lists[400 + 55 * 4]) > 0.1, "the weak ones give their light together");
        assert!(!Painter::tiles_of(&lamps[..9], &g, 10, 10, 16).1);
    }

    /// Draws a small picture where a GPU is there: a lamp, a person before it, rain, a fire and a panel of the interface.
    #[test]
    fn a_picture_comes_out() {
        use egui::epaint;
        let instance = Instance::new(InstanceDescriptor::new_without_display_handle());
        let Ok(mut p) = pollster::block_on(Painter::new(&instance, None, 480, 300)) else { eprintln!("no GPU here"); return };
        let post = plank(&mut p, "post", 32, 64);
        p.set_ground(vec![Material::named("concrete_wet", vec![], vec![]), Material::named("water", vec![], vec![])], 24, 24, &(0..24 * 24).map(|i| u8::from(i % 24 > 18)).collect::<Vec<_>>()).expect("a ground");
        p.finish_loading();
        assert!(p.complaints().is_empty());
        let mut s = Scene { sky: Sky { rain: 0.5, wet: 0.6, ..Sky::default() }, camera: Camera { x: 12.0, y: 12.0, ..Camera::default() }, ..Scene::default() };
        s.lamps.push(Lamp::new(10.0, 14.0, 1.5, [1.0, 0.7, 0.4], 5.0));
        s.emitters.push(Emitter::new(EmitterKind::Fire, 14.0, 9.0, 0.0, 1.0));
        s.sprites.push(Sprite { behind: 1.0, ..Sprite::body(post, (0, false), 11.0, 14.0) });
        s.sprites.push(Sprite { fade: 0.4, ..Sprite::at(post, 0, 12.0, 14.0) });
        s.reveal = Some(Reveal { x: 12.0, y: 12.0, radius: 2.0, amount: 1.0 });
        let mut mesh = epaint::Mesh::with_texture(egui::TextureId::Managed(0));
        mesh.add_colored_rect(egui::Rect::from_min_size(egui::pos2(400.0, 20.0), egui::vec2(60.0, 40.0)), egui::Color32::from_rgb(20, 240, 40));
        let mut textures = egui::TexturesDelta::default();
        textures.set.insert(egui::TextureId::Managed(0), [epaint::ImageDelta::full(egui::ColorImage::filled([2, 2], egui::Color32::WHITE), egui::TextureOptions::LINEAR)].into_iter().collect());
        let mut panel = InterfaceFrame {
            meshes: vec![egui::ClippedPrimitive { clip_rect: egui::Rect::EVERYTHING, primitive: epaint::Primitive::Mesh(mesh) }],
            textures,
            pixels_per_point: 1.0,
        };
        for scale in [1.0, 0.5] {
            p.quality = Quality { scale, auto: false, ..Quality::default() };
            for i in 0..4 { p.draw(&s, if i == 0 || i == 3 { Some(&panel) } else { None }); s.time += 0.1 }
            // egui insists that somebody took them.
            panel.textures.clear();
            let shot = p.read();
            let light = |x: u32, y: u32| { let mut sum = 0; for j in 0..16 { for i in 0..16 { let k = ((y + j) * shot.w + x + i) as usize * 4; sum += shot.px[k..k + 3].iter().map(|&v| u32::from(v)).sum::<u32>() } } sum / 768 };
            let at = |x: f32, y: f32| { let (a, b) = p.view(&s.camera).to_screen(x, y, 0.0); light(a as u32, b as u32) };
            assert!(at(10.0, 14.6) > at(13.0, 19.0) + 12, "a lamp gives light at scale {scale}: {} and {}", at(10.0, 14.6), at(13.0, 19.0));
            let k = (40 * shot.w + 430) as usize * 4;
            assert!(shot.px[k + 1] > 220 && shot.px[k] < 60, "the panel is on top: {:?}", &shot.px[k..k + 4]);
        }
    }

    #[test]
    fn places_and_pixels_agree() {
        for (x, y, z) in [(0.0, 0.0, 0.0), (12.5, -3.0, 1.8), (-40.0, 77.0, 5.2)] {
            let (sx, sy) = project(x, y, z);
            let (u, v) = unproject(sx, sy, z);
            assert!((u - x).hypot(v - y) < 1e-3);
            let view = View { camera: Camera { x: 10.0, y: 4.0, zoom: 1.25, shake: 0.0 }, w: 1920.0, h: 1080.0 };
            let (px, py) = view.to_screen(x, y, z);
            let (u, v) = view.to_ground(px, py, z);
            assert!((u - x).hypot(v - y) < 1e-3);
        }
        assert_eq!(project(1.0, 0.0, 0.0), (80.0, 40.0));
    }
}
