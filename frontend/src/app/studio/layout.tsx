import { StudioSidebar } from "@/components/studio-sidebar";

export default function StudioLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="min-h-screen bg-[#050816] text-white">
      <div className="mx-auto grid w-full max-w-[1600px] gap-4 p-4 lg:grid-cols-[280px_minmax(0,1fr)]">
        <StudioSidebar />
        {children}
      </div>
    </main>
  );
}
