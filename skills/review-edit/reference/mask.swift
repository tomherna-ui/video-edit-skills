// REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
// copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import Vision; import CoreImage; import AppKit
let a=CommandLine.arguments; let url=URL(fileURLWithPath:a[1])
let req=VNGenerateForegroundInstanceMaskRequest(); let h=VNImageRequestHandler(url:url)
try h.perform([req]); guard let r=req.results?.first else { print("no subject"); exit(1) }
let buf=try r.generateScaledMaskForImage(forInstances:r.allInstances, from:h)
let ci=CIImage(cvPixelBuffer:buf); let ctx=CIContext()
let cg=ctx.createCGImage(ci,from:ci.extent)!; let rep=NSBitmapImageRep(cgImage:cg)
try rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:a[2])); print("ok",ci.extent)
