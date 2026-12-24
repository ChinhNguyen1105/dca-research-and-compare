import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/features/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          canvas: "#FFF2F2",
          mist: "#A9B5DF",
          indigo: "#7886C7",
          navy: "#2D336B",
        },
      },
      boxShadow: {
        minimal: "0 1px 3px 0 rgba(45, 51, 107, 0.05), 0 1px 2px -1px rgba(45, 51, 107, 0.03)",
        elevated: "0 10px 25px -5px rgba(45, 51, 107, 0.08)",
      },
    },
  },
  plugins: [],
};

export default config;