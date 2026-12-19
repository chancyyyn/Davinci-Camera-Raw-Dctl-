// Usage: metal shader.metal pixels.f32 settings.i32 output.f32
import Foundation
import Metal
func run() throws {
    let args = CommandLine.arguments
    guard let gpu = MTLCreateSystemDefaultDevice() else { fatalError("No Metal device") }
    let options = MTLCompileOptions()
    if #available(macOS 15.0, *) { options.mathMode = .fast }
    let source = try String(contentsOfFile:args[1], encoding:.utf8)
    let lib = try gpu.makeLibrary(source:source, options:options)
    let state = try gpu.makeComputePipelineState(function:lib.makeFunction(name:"render")!)
    let queue = gpu.makeCommandQueue()!
    func read(_ name:String) throws -> MTLBuffer {
        let data = try Data(contentsOf:URL(fileURLWithPath:name))
        return data.withUnsafeBytes { gpu.makeBuffer(bytes:$0.baseAddress!,length:data.count,options:.storageModeShared)! }
    }
    let pixels = try read(args[2]), params = try read(args[3])
    let n = pixels.length / 12
    let output = gpu.makeBuffer(length:pixels.length,options:.storageModeShared)!
    var result = Data()
    let stride = Int(params.contents().load(as:Int32.self))*4
    for offset in Swift.stride(from:4,to:params.length,by:stride) {
        let cmd = queue.makeCommandBuffer()!
        let enc = cmd.makeComputeCommandEncoder()!
        enc.setComputePipelineState(state)
        enc.setBuffer(pixels,offset:0,index:0)
        enc.setBuffer(output,offset:0,index:1)
        enc.setBytes(params.contents().advanced(by:offset),length:stride,index:2)
        enc.dispatchThreads(MTLSize(width:n,height:1,depth:1),threadsPerThreadgroup:MTLSize(width:128,height:1,depth:1))
        enc.endEncoding()
        cmd.commit()
        cmd.waitUntilCompleted()
        if let error = cmd.error {throw error}
        if n >= 100000 {print("GPU ms", 1000*(cmd.gpuEndTime-cmd.gpuStartTime))}
        result.append(output.contents().assumingMemoryBound(to:UInt8.self), count:pixels.length)
    }
    try result.write(to:URL(fileURLWithPath:args[4]))
    print(gpu.name, n, "pixels,", (params.length-4)/stride, "settings")
}
do {try run()} catch {print(error); exit(1)}
