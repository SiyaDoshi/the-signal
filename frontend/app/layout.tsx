import type { Metadata } from "next";
import Link from "next/link";
import { Inter, Newsreader } from "next/font/google";
import { SITE } from "../lib/options";
import "./globals.css";

const serif = Newsreader({ subsets: ["latin"], variable: "--font-serif", display: "swap", style: ["normal", "italic"] });
const sans = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: "The Signal — the tech news that matters, explained", template: "%s · The Signal" },
  description: "A calm daily and weekly briefing for people who work in technology: what happened, why it matters, and who it affects. Every story cited.",
  alternates: { types: { "application/rss+xml": "/rss.xml" } },
  openGraph: { siteName: "The Signal", type: "website" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${serif.variable} ${sans.variable}`}>
      <body>
        <header className="nav">
          <div className="nav-inner">
            <Link className="wordmark" href="/">The Signal<span>.</span></Link>
            <nav aria-label="Main">
              <Link className="hide-sm" href="/">Today</Link>
              <Link href="/?edition=weekly">Weekly</Link>
              <Link href="/archive">Archive</Link>
              <Link className="hide-sm" href="/about">How it works</Link>
            </nav>
            <Link className="button filled" href="/subscribe">Subscribe</Link>
          </div>
        </header>
        {children}
        <footer className="site">
          <div>The Signal — the tech news that matters, explained. Every story links its sources.</div>
          <nav>
            <Link href="/archive">Archive</Link>
            <Link href="/about">How it works</Link>
            <Link href="/subscribe">Subscribe</Link>
            <a href="/rss.xml">RSS</a>
          </nav>
        </footer>
      </body>
    </html>
  );
}
