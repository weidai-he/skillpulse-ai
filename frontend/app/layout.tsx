import "./globals.css";
import "@fontsource-variable/inter";
export const metadata = {
  title: "SkillPulse AI | Market Intelligence",
  description: "Research U.S. data and AI job postings.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
