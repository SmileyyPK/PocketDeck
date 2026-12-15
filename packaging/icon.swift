import Foundation
import CoreGraphics
import ImageIO

let rgb = CGColorSpaceCreateDeviceRGB()
let ctx = CGContext(data:nil,width:1024,height:1024,bitsPerComponent:8,bytesPerRow:0,space:rgb,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
ctx.scaleBy(x:10.24,y:10.24)
func box(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat,_ r:CGFloat) {
    ctx.addPath(CGPath(roundedRect:CGRect(x:x,y:y,width:w,height:h),cornerWidth:r,cornerHeight:r,transform:nil))
    ctx.fillPath()
}
ctx.setFillColor(red:0.063,green:0.063,blue:0.071,alpha:1)
box(0,0,100,100,24)
ctx.setFillColor(red:1,green:0.165,blue:0.24,alpha:1)
box(17,53,30,30,8)
box(53,53,30,30,8)
box(17,17,30,30,8)
ctx.setFillColor(gray:1,alpha:1)
box(53,28.5,30,7,3.5)
box(64.5,17,7,30,3.5)
let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath:"packaging/icon.png") as CFURL,"public.png" as CFString,1,nil)!
CGImageDestinationAddImage(dest,ctx.makeImage()!,nil)
precondition(CGImageDestinationFinalize(dest))
