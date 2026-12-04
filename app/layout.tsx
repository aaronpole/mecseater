import './globals.css';
import Script from 'next/script';
import type { Metadata, Viewport } from 'next';
import { Analytics } from '@vercel/analytics/next';
import { Navbar } from '@/components/navbar';
import { Footer } from '@/components/footer';

export const metadata: Metadata = {
  title: 'MECSeater — Student Exam Seating Lookup',
  description: 'Instant exam hall and seat allocation lookup for students.',
  other: {
    'google-adsense-account': 'ca-pub-1983616767158216',
  },
};

export const viewport: Viewport = {
  themeColor: '#090909',
  width: 'device-width',
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <head>
        <Script
          async
          src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1983616767158216"
          crossOrigin="anonymous"
          strategy="beforeInteractive"
        />
      </head>
      <body className="flex min-h-screen flex-col bg-[#090909] text-white font-sans antialiased selection:bg-white selection:text-[#090909]">
        <Navbar />
        <div className="flex-1 w-full">{children}</div>
        <Footer />
        <Analytics />
      </body>
    </html>
  );
}
