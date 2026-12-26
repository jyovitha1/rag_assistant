import "./globals.css";

export const metadata = {
  title: "Intelligent Multimodal RAG Assistant",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
