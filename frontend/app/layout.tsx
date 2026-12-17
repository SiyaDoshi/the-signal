import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
export const metadata:Metadata={title:"The Signal — A clearer view of technology",description:"A thoughtful briefing on what's happening across the technology industry."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><header className="nav"><div className="nav-inner"><Link className="wordmark" href="/">The Signal<span>.</span></Link><nav aria-label="Main navigation"><Link href="/?edition=daily">Daily</Link><Link href="/?edition=weekly">Weekly</Link><Link href="/archive">Archive</Link></nav><Link className="nav-sub" href="/subscribe">Subscribe <span aria-hidden="true">↗</span></Link></div></header>{children}<footer><Link className="wordmark" href="/">The Signal<span>.</span></Link><p>A clearer view of technology.</p><Link href="/subscribe">Newsletter preferences</Link></footer></body></html>}
