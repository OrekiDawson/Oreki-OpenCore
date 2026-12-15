// macOS 实机诊断。离屏绘制双色图案并验证回读数据。
import Foundation
import Metal
import IOKit

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

// 从 Metal 对应的 IORegistry 服务向上查找最近的 PCI 设备。
func isVega7(_ device: MTLDevice) -> Bool {
    var node = IOServiceGetMatchingService(kIOMainPortDefault, IORegistryEntryIDMatching(device.registryID))
    while node != 0 {
        let current = node
        defer { IOObjectRelease(current) }
        if IOObjectConformsTo(current, "IOPCIDevice") != 0 {
            func property(_ name: String) -> Data? {
                IORegistryEntryCreateCFProperty(current, name as CFString, kCFAllocatorDefault, 0)?.takeRetainedValue() as? Data
            }
            return property("vendor-id") == Data([0x02, 0x10, 0, 0]) &&
                   property("device-id") == Data([0x38, 0x16, 0, 0])
        }
        guard IORegistryEntryGetParentEntry(current, kIOServicePlane, &node) == KERN_SUCCESS else { return false }
    }
    return false
}

let devices = MTLCopyAllDevices()
print("Metal devices: \(devices.count)")
for d in devices { print("Device: \(d.name), removable: \(d.isRemovable)") }
guard let gpu = MTLCreateSystemDefaultDevice() else { fail("No default Metal device") }
print("Default: \(gpu.name)")
guard isVega7(gpu) else { fail("Default Metal GPU does not resolve to PCI 1002:1638") }
let shader = """
#include <metal_stdlib>
using namespace metal;
vertex float4 vmain(uint id [[vertex_id]]) {
    constexpr float2 points[3] = {float2(-1, -1), float2(3, -1), float2(-1, 3)};
    return float4(points[id], 0, 1);
}
fragment float4 fmain(float4 p [[position]]) {
    return p.x < 128.0f ? float4(1,0,0,1) : float4(0,1,0,1);
}
"""
let library = try gpu.makeLibrary(source: shader, options: nil)
let pipeline = MTLRenderPipelineDescriptor()
pipeline.vertexFunction = library.makeFunction(name: "vmain")
pipeline.fragmentFunction = library.makeFunction(name: "fmain")
pipeline.colorAttachments[0].pixelFormat = .rgba8Unorm
let state = try gpu.makeRenderPipelineState(descriptor: pipeline)
let side = 256, row = side * 4
let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: side, height: side, mipmapped: false)
spec.usage = .renderTarget
spec.storageMode = .private
guard let image = gpu.makeTexture(descriptor: spec),
      let buffer = gpu.makeBuffer(length: row * side, options: .storageModeShared),
      let queue = gpu.makeCommandQueue(), let command = queue.makeCommandBuffer() else { fail("Allocation failed") }
let pass = MTLRenderPassDescriptor()
pass.colorAttachments[0].texture = image
pass.colorAttachments[0].loadAction = .clear
pass.colorAttachments[0].clearColor = MTLClearColorMake(0, 0, 1, 1)
pass.colorAttachments[0].storeAction = .store
guard let render = command.makeRenderCommandEncoder(descriptor: pass) else { fail("No render encoder") }
render.setRenderPipelineState(state)
render.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
render.endEncoding()
guard let blit = command.makeBlitCommandEncoder() else { fail("No blit encoder") }
blit.copy(from: image, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
          sourceSize: MTLSize(width: side, height: side, depth: 1), to: buffer,
          destinationOffset: 0, destinationBytesPerRow: row, destinationBytesPerImage: row * side)
blit.endEncoding()
command.commit()
command.waitUntilCompleted()
guard command.status == .completed else { fail(command.error?.localizedDescription ?? "GPU command failed") }
let words = buffer.contents().bindMemory(to: UInt32.self, capacity: side * side)
for pixel in 0..<(side * side) {
    let expected: UInt32 = pixel % side < 128 ? 0xff0000ff : 0xff00ff00
    if words[pixel].littleEndian != expected { fail("Unexpected pixel at \(pixel)") }
}
print("Offscreen render verified: \(side * side) pixels")
