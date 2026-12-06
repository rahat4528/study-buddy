import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#E7F1EC",
          600: "#1E6B4F",
          700: "#154E39",
        },
      },
    },
  },
  plugins: [],
};

export default config;
