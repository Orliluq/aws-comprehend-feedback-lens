
import type { Metadata } from "next";
import { AuthGate } from "@/components/auth/AuthGate";
import "./globals.css";

export const metadata: Metadata = {
  title: "Feedback Lens | Amazon Comprehend",
  description:
    "Analiza el sentimiento y las frases clave de los comentarios de tus clientes.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es">
      <body suppressHydrationWarning>
        <AuthGate>{children}</AuthGate>
      </body>
    </html>
  );
}

