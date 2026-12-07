import { useCallback, useEffect, useState } from "react";
import './HeroSlideshow.css';

const HERO_IMAGES = [
  {
    src: "/images/hero/hyderabad-slide-1.png",
    alt: "Hyderabad cityscape representing connected civic services",
    position: "center",
  },
  {
    src: "/images/hero/hyderabad-slide-2.png",
    alt: "Hyderabad urban infrastructure and community",
    position: "center",
  },
];

const SLIDE_INTERVAL = 10_000;

export function HeroSlideshow() {
  const [activeIndex, setActiveIndex] = useState(0);

  const showNext = useCallback(() => {
    setActiveIndex((current) => (current + 1) % HERO_IMAGES.length);
  }, []);

  const showPrevious = useCallback(() => {
    setActiveIndex(
      (current) =>
        (current - 1 + HERO_IMAGES.length) % HERO_IMAGES.length
    );
  }, []);

  useEffect(() => {
    const intervalId = window.setInterval(showNext, SLIDE_INTERVAL);

    return () => window.clearInterval(intervalId);
  }, [showNext]);

  return (
    <div className="hero-slideshow">
      <div className="hero-slides">
        {HERO_IMAGES.map((image, index) => (
          <div
            className={`hero-slide${index === activeIndex ? " active" : ""}`}
            key={image.src}
            aria-hidden={index !== activeIndex}
          >
            <img
              src={image.src}
              alt={index === activeIndex ? image.alt : ""}
              style={{ "--pos-m": image.position }}
              loading={index === 0 ? "eager" : "lazy"}
              draggable="false"
            />
          </div>
        ))}
      </div>

      <div className="hero-slide-overlay" aria-hidden="true" />

      <button
        type="button"
        className="hero-nav hero-nav-prev"
        onClick={showPrevious}
        aria-label="Previous slide"
      >
        <span aria-hidden="true">‹</span>
      </button>

      <button
        type="button"
        className="hero-nav hero-nav-next"
        onClick={showNext}
        aria-label="Next slide"
      >
        <span aria-hidden="true">›</span>
      </button>

      <div className="hero-dots" aria-label="Select a slide">
        {HERO_IMAGES.map((image, index) => (
          <button
            type="button"
            key={image.src}
            className={`hero-dot${index === activeIndex ? " active" : ""}`}
            onClick={() => setActiveIndex(index)}
            aria-label={`Show slide ${index + 1}`}
            aria-current={index === activeIndex ? "true" : undefined}
          />
        ))}
      </div>
    </div>
  );
}
export default HeroSlideshow;
