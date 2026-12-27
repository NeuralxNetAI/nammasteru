import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Nammasteru — Offline Kids Learning Studio",
  description: "100% offline-first animated syllabus platform for ages 5–10",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <header className="sticky top-0 z-20 border-b border-blue-100 bg-white/90 backdrop-blur">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="flex items-center gap-2 text-xl font-extrabold text-blue-700">
              <span aria-hidden="true">🦉</span>
              <span>Nammasteru</span>
            </Link>
            <nav className="flex items-center gap-3 text-sm font-semibold">
              <Link
                href="/student"
                className="rounded-full bg-amber-100 px-4 py-1.5 text-amber-900 transition hover:bg-amber-200"
              >
                Student Canvas
              </Link>
              <Link
                href="/teacher"
                className="rounded-full bg-blue-100 px-4 py-1.5 text-blue-900 transition hover:bg-blue-200"
              >
                Teacher Portal
              </Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
