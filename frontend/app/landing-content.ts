/** Text for the landing page. Edit prices and wording here. */

export const FEATURES = [
  {
    title: "Strategy testing with real costs",
    text: "Your trading idea is run on years of market data with fees and slippage taken out of every trade.",
  },
  {
    title: "No peeking at the future",
    text: "Automated tests check that a strategy only uses prices it could have known at the time.",
  },
  {
    title: "Tested on unseen data",
    text: "The pass mark is written down first, then the strategy is judged on a period it was not tuned on.",
  },
  {
    title: "Live practice trading",
    text: "Watch 10 crypto markets and follow simulated trades. No real money is ever used.",
  },
  {
    title: "Built-in risk limits",
    text: "Practice day trades are capped by risk per trade, open positions, daily loss and total drawdown.",
  },
  {
    title: "Every decision logged",
    text: "See why each practice trade was taken or blocked, step by step.",
  },
];

export const STEPS = [
  { title: "Describe your idea", text: "Tell us when you would buy, when you would sell, and which coins." },
  { title: "We test it", text: "We agree on the pass mark, then run it on historical data with costs included." },
  { title: "Get the honest answer", text: "You receive a plain report, including when the answer is that it loses money." },
];

export const PLANS = [
  {
    name: "Practice",
    price: "$0",
    unit: "free, runs on your computer",
    text: "Learn how a strategy behaves without risking anything.",
    items: ["Live market dashboard", "Simulated day trading", "Risk limits and decision log"],
    cta: "Open the dashboard",
    href: "/day-trading",
    featured: false,
  },
  {
    name: "Strategy Report",
    price: "$49",
    unit: "per strategy",
    text: "Find out if your idea holds up before you put money on it.",
    items: [
      "One strategy on up to 10 coins",
      "Fees and slippage included",
      "Unseen-data test with a pass or fail verdict",
      "Written report in plain language",
    ],
    cta: "Request a report",
    href: "#contact",
    featured: true,
  },
  {
    name: "Custom Build",
    price: "From $299",
    unit: "per project",
    text: "A testing tool or dashboard made for your needs.",
    items: ["Custom strategy rules", "Your own dashboard views", "Source code and documentation", "Practice trading only"],
    cta: "Discuss a project",
    href: "#contact",
    featured: false,
  },
];

export const FAQ = [
  {
    q: "Will this make me money?",
    a: "No promise of that. It is a testing and learning tool. Most strategies we have tested lost money on recent data.",
  },
  {
    q: "Does it trade with real money?",
    a: "No. It never connects to your exchange account and never places a real order.",
  },
  {
    q: "Do you sell buy or sell signals?",
    a: "No. Nothing here is financial advice or a recommendation to buy or sell.",
  },
  {
    q: "What if my strategy fails the test?",
    a: "The report says so and shows why. Learning that before spending real money is the point.",
  },
];
