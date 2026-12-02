import '../globals.css';

export const metadata = { title: 'Image Steganography', description: 'Hide and recover messages in images.' };

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
