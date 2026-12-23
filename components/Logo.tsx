// RGENT 로고 41번 (R = 옆얼굴·목, G = 귓바퀴). 원장 확정본, 도형 경로는 원본 SVG 그대로입니다.
// 원본 파일: public/brand/rgent-logo-41-color.svg, public/brand/rgent-logo-41-dark.svg
const colors = {
  color: { neck: "#E5552B", body: "#17463C", ear: "#E5552B" },
  dark: { neck: "#FF8A5F", body: "#FFFFFF", ear: "#FF8A5F" },
};

export function Logo({ variant = "color", className, title }: { variant?: "color" | "dark"; className?: string; title?: string }) {
  const c = colors[variant];
  return <svg className={className} viewBox="190 100 616 1000" xmlns="http://www.w3.org/2000/svg" role={title ? "img" : undefined} aria-label={title} aria-hidden={title ? undefined : true} focusable="false">
    <path fillRule="evenodd" d="M 600.0,792.0 C 604.0,900.0 670.0,1010.0 806.0,1100.0 L 719.6,1100.0 C 590.4,1005.0 535.0,890.0 531.0,792.0 Z" fill={c.neck} />
    <path fillRule="evenodd" d="M 190,100 L 500,100 C 634,100 712,166 730,262 C 736,298 720,318 720,344 C 720,372 750,412 780,464 C 794,490 784,508 754,513 C 742,515 739,523 744,535 C 750,550 764,556 762,572 C 760,585 744,588 744,597 C 744,606 757,611 755,626 C 753,644 734,648 736,668 C 739,694 754,708 744,736 C 728,776 676,790 600,792 L 535.0,792.0 C 539.0,890.0 594.4,1005.0 723.6,1100.0 L 641.3,1100.0 C 518.7,1000.0 474.0,880.0 470.0,792.0 L 306,792 L 306,1100 L 190,1100 Z M 306.0,204.4 433.6,204.4 C 559.9,204.4 625.0,286.5 625.0,446.0 C 625.0,615.1 567.8,687.6 446.4,687.6 L 306.0,687.6 Z" fill={c.body} />
    <path d="M 548,372 C 540,300 486,262 428,272 C 352,286 320,362 334,446 C 346,520 384,600 440,612 C 498,622 530,574 526,500 L 446,500" transform="translate(69.84 48.13) scale(0.8914)" fill="none" stroke={c.ear} strokeWidth={56} strokeLinecap="round" strokeLinejoin="round" />
  </svg>;
}
