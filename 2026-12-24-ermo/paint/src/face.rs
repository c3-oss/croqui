//! Paints the interface that `egui` lays out.

use egui::{TextureId, epaint};
use std::collections::HashMap;
use wgpu::*;

/// What `egui` wants on the screen: `ctx.tessellate(output.shapes, output.pixels_per_point)` and the textures it changed.
/// Give the textures of every pass of `egui`, also of those that are not drawn, and `textures.clear()` after the draw: `egui` panics when changes are dropped.
#[derive(Default)]
pub struct InterfaceFrame { pub meshes: Vec<egui::ClippedPrimitive>, pub textures: egui::TexturesDelta, pub pixels_per_point: f32 }

pub(crate) struct Face {
    pipe: RenderPipeline, group: BindGroupLayout, glass: Buffer, glass_group: BindGroup,
    soft: Sampler, sharp: Sampler,
    pictures: HashMap<TextureId, (Option<Texture>, BindGroup)>,
    corners: Buffer, order: Buffer,
    next: u64,
}
const CORNER: u64 = size_of::<epaint::Vertex>() as u64;

fn buffer(device: &Device, size: u64, usage: BufferUsages) -> Buffer { device.create_buffer(&BufferDescriptor { label: Some("face"), size, usage: usage | BufferUsages::COPY_DST, mapped_at_creation: false }) }

impl Face {
    pub fn new(device: &Device, module: &ShaderModule, format: TextureFormat) -> Face {
        let entry = |binding, ty| BindGroupLayoutEntry { binding, visibility: ShaderStages::VERTEX_FRAGMENT, ty, count: None };
        let whole = device.create_bind_group_layout(&BindGroupLayoutDescriptor { label: None, entries: &[entry(30, BindingType::Buffer { ty: BufferBindingType::Uniform, has_dynamic_offset: false, min_binding_size: None })] });
        let group = device.create_bind_group_layout(&BindGroupLayoutDescriptor { label: None, entries: &[
            entry(3, BindingType::Texture { sample_type: TextureSampleType::Float { filterable: true }, view_dimension: TextureViewDimension::D2, multisampled: false }),
            entry(4, BindingType::Sampler(SamplerBindingType::Filtering)),
        ] });
        let layout = device.create_pipeline_layout(&PipelineLayoutDescriptor { label: None, bind_group_layouts: &[Some(&whole), Some(&group)], immediate_size: 0 });
        let attributes = vertex_attr_array![0 => Float32x2, 1 => Float32x2, 2 => Unorm8x4];
        let over = |src_factor| BlendComponent { src_factor, dst_factor: BlendFactor::OneMinusSrcAlpha, operation: BlendOperation::Add };
        let pipe = device.create_render_pipeline(&RenderPipelineDescriptor {
            label: Some("face"), layout: Some(&layout),
            vertex: VertexState { module, entry_point: Some("face_v"), compilation_options: Default::default(), buffers: &[Some(VertexBufferLayout { array_stride: CORNER, step_mode: VertexStepMode::Vertex, attributes: &attributes })] },
            primitive: PrimitiveState::default(), depth_stencil: None, multisample: Default::default(),
            fragment: Some(FragmentState { module, entry_point: Some("face_f"), compilation_options: Default::default(), targets: &[Some(ColorTargetState { format, blend: Some(BlendState { color: over(BlendFactor::One), alpha: over(BlendFactor::One) }), write_mask: ColorWrites::ALL })] }),
            multiview_mask: None, cache: None,
        });
        let glass = buffer(device, 16, BufferUsages::UNIFORM);
        let sampler = |f| device.create_sampler(&SamplerDescriptor { mag_filter: f, min_filter: f, ..Default::default() });
        Face {
            glass_group: device.create_bind_group(&BindGroupDescriptor { label: None, layout: &whole, entries: &[BindGroupEntry { binding: 30, resource: glass.as_entire_binding() }] }),
            pipe, group, glass, soft: sampler(FilterMode::Linear), sharp: sampler(FilterMode::Nearest), pictures: HashMap::new(),
            corners: buffer(device, 1 << 20, BufferUsages::VERTEX), order: buffer(device, 1 << 19, BufferUsages::INDEX), next: 0,
        }
    }

    fn bind(&self, device: &Device, view: &TextureView, sharp: bool) -> BindGroup {
        device.create_bind_group(&BindGroupDescriptor { label: None, layout: &self.group, entries: &[BindGroupEntry { binding: 3, resource: BindingResource::TextureView(view) }, BindGroupEntry { binding: 4, resource: BindingResource::Sampler(if sharp { &self.sharp } else { &self.soft }) }] })
    }
    /// Takes a picture whose colour is already multiplied by its alpha.
    pub fn register(&mut self, device: &Device, view: &TextureView, own: Option<Texture>) -> TextureId {
        self.next += 1;
        let id = TextureId::User(self.next);
        let group = self.bind(device, view, false);
        self.pictures.insert(id, (own, group));
        id
    }
    pub fn drop_picture(&mut self, id: TextureId) { self.pictures.remove(&id); }

    fn learn(&mut self, device: &Device, queue: &Queue, id: TextureId, delta: &epaint::ImageDelta) {
        let epaint::ImageData::Color(image) = &delta.image;
        let [w, h] = image.resolution().map(|v| v as u32);
        if w == 0 || h == 0 { return }
        let at = delta.pos.map_or([0, 0], |p| p.map(|v| v as u32));
        if delta.pos.is_none() {
            let t = crate::gpu::texture(device, w, h, 1, 1, TextureFormat::Rgba8Unorm, false);
            let group = self.bind(device, &t.create_view(&TextureViewDescriptor::default()), delta.options.magnification == epaint::textures::TextureFilter::Nearest);
            self.pictures.insert(id, (Some(t), group));
        }
        if let Some((Some(t), _)) = self.pictures.get(&id) && at[0] + w <= t.width() && at[1] + h <= t.height() { crate::gpu::write(queue, t, 0, 0, at, [w, h], bytemuck::cast_slice(image.pixels())) }
    }

    pub fn take(&mut self, device: &Device, queue: &Queue, textures: &egui::TexturesDelta) { for (id, deltas) in &textures.set { for d in deltas { self.learn(device, queue, *id, d) } } }
    pub fn forget(&mut self, textures: &egui::TexturesDelta) { for id in &textures.free { self.pictures.remove(id); } }

    pub fn paint(&mut self, device: &Device, queue: &Queue, coder: &mut CommandEncoder, target: &TextureView, size: (u32, u32), frame: &InterfaceFrame) {
        self.take(device, queue, &frame.textures);
        let unit = frame.pixels_per_point.max(0.1);
        queue.write_buffer(&self.glass, 0, bytemuck::cast_slice(&[size.0 as f32 / unit, size.1 as f32 / unit, 0.0, 0.0]));
        let (mut corners, mut order) = (Vec::<epaint::Vertex>::new(), Vec::<u32>::new());
        let mut parts = vec![];
        for p in &frame.meshes {
            let epaint::Primitive::Mesh(m) = &p.primitive else { continue };
            let edge = |v: f32, top: u32| (v * unit).round().clamp(0.0, top as f32) as u32;
            let (l, t, r, b) = (edge(p.clip_rect.min.x, size.0), edge(p.clip_rect.min.y, size.1), edge(p.clip_rect.max.x, size.0), edge(p.clip_rect.max.y, size.1));
            if r <= l || b <= t || m.indices.is_empty() { continue }
            let first = corners.len() as u32;
            parts.push(([l, t, r - l, b - t], m.texture_id, order.len() as u32));
            corners.extend_from_slice(&m.vertices);
            order.extend(m.indices.iter().map(|i| i + first));
        }
        if !parts.is_empty() {
            let room = |b: &mut Buffer, need: usize, usage| if b.size() < need as u64 { *b = buffer(device, (need as u64).next_power_of_two(), usage) };
            room(&mut self.corners, size_of_val(&corners[..]), BufferUsages::VERTEX);
            room(&mut self.order, size_of_val(&order[..]), BufferUsages::INDEX);
            queue.write_buffer(&self.corners, 0, bytemuck::cast_slice(&corners));
            queue.write_buffer(&self.order, 0, bytemuck::cast_slice(&order));
            let mut pass = coder.begin_render_pass(&RenderPassDescriptor { label: Some("face"), color_attachments: &[Some(RenderPassColorAttachment { view: target, depth_slice: None, resolve_target: None, ops: Operations { load: LoadOp::Load, store: StoreOp::Store } })], ..Default::default() });
            pass.set_pipeline(&self.pipe);
            pass.set_bind_group(0, &self.glass_group, &[]);
            pass.set_vertex_buffer(0, self.corners.slice(..));
            pass.set_index_buffer(self.order.slice(..), IndexFormat::Uint32);
            for (i, &([l, t, w, h], id, first)) in parts.iter().enumerate() {
                let Some((_, group)) = self.pictures.get(&id) else { continue };
                pass.set_scissor_rect(l, t, w, h);
                pass.set_bind_group(1, group, &[]);
                pass.draw_indexed(first..parts.get(i + 1).map_or(order.len() as u32, |p| p.2), 0, 0..1);
            }
            // WebGL shows the picture through the last clip that was set.
            pass.set_scissor_rect(0, 0, size.0, size.1);
        }
        self.forget(&frame.textures);
    }
}
