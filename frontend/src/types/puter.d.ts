export {};

declare global {
  interface Window {
    puter?: {
      ai?: {
        txt2img?: (prompt: string, options?: Record<string, unknown>) => Promise<string>;
        txt2vid?: (prompt: string, options?: Record<string, unknown>) => Promise<string>;
        chat?: (prompt: string, options?: Record<string, unknown>) => Promise<string>;
      };
    };
  }
}
