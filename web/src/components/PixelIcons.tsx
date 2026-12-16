import React from 'react';

interface IconProps {
  className?: string;
}

export const PixelBookshelfIcon: React.FC<IconProps> = ({ className = 'h-7 w-7' }) => (
  <svg viewBox="0 0 16 16" shapeRendering="crispEdges" className={className}>
    <rect width="16" height="16" fill="#3a2413" />
    <rect x="1" y="1" width="14" height="2" fill="#b98e54" />
    <rect x="1" y="7" width="14" height="2" fill="#a87d46" />
    <rect x="1" y="13" width="14" height="2" fill="#8f6736" />
    {/* Top row books */}
    <rect x="2" y="3" width="3" height="4" fill="#a5302c" />
    <rect x="3" y="4" width="1" height="1" fill="#f3cf7a" />
    <rect x="6" y="3" width="2" height="4" fill="#2c5e8a" />
    <rect x="9" y="3" width="3" height="4" fill="#3a7d44" />
    <rect x="12" y="3" width="2" height="4" fill="#c98f32" />
    {/* Bottom row books */}
    <rect x="2" y="9" width="2" height="4" fill="#704285" />
    <rect x="5" y="9" width="3" height="4" fill="#c48a34" />
    <rect x="6" y="10" width="1" height="2" fill="#fff0c4" />
    <rect x="9" y="9" width="2" height="4" fill="#2d6e70" />
    <rect x="12" y="9" width="2" height="4" fill="#9c3b38" />
  </svg>
);

export const PixelExeBookIcon: React.FC<IconProps> = ({ className = 'h-9 w-9' }) => (
  <svg viewBox="0 0 16 16" shapeRendering="crispEdges" className={className}>
    <rect x="3" y="2" width="10" height="12" fill="#6b2826" />
    <rect x="4" y="2" width="8" height="11" fill="#9e3733" />
    <rect x="3" y="2" width="2" height="12" fill="#4f1c1a" />
    <rect x="5" y="4" width="5" height="2" fill="#f3cb68" />
    <rect x="6" y="3" width="3" height="4" fill="#f3cb68" />
    <rect x="4" y="13" width="9" height="1" fill="#efe3c8" />
    <rect x="11" y="13" width="1" height="2" fill="#d63b3b" />
  </svg>
);

export const PixelJsonScrollIcon: React.FC<IconProps> = ({ className = 'h-9 w-9' }) => (
  <svg viewBox="0 0 16 16" shapeRendering="crispEdges" className={className}>
    <rect x="3" y="2" width="10" height="2" fill="#c59653" />
    <rect x="2" y="2" width="1" height="2" fill="#825b2a" />
    <rect x="13" y="2" width="1" height="2" fill="#825b2a" />
    <rect x="4" y="4" width="8" height="8" fill="#f3e6ca" />
    <rect x="5" y="5" width="4" height="1" fill="#5e4326" />
    <rect x="6" y="7" width="5" height="1" fill="#8c6239" />
    <rect x="6" y="9" width="4" height="1" fill="#3a6b7c" />
    <rect x="5" y="11" width="3" height="1" fill="#5e4326" />
    <rect x="3" y="12" width="10" height="2" fill="#b38444" />
    <rect x="2" y="12" width="1" height="2" fill="#755023" />
    <rect x="13" y="12" width="1" height="2" fill="#755023" />
  </svg>
);

export const PixelUninstallIcon: React.FC<IconProps> = ({ className = 'h-9 w-9' }) => (
  <svg viewBox="0 0 16 16" shapeRendering="crispEdges" className={className}>
    {/* Feather / Clean brush + chest latch */}
    <rect x="10" y="2" width="2" height="2" fill="#8b5e34" />
    <rect x="8" y="4" width="2" height="2" fill="#8b5e34" />
    <rect x="6" y="6" width="3" height="3" fill="#cfa368" />
    <rect x="3" y="8" width="5" height="4" fill="#e6c88a" />
    <rect x="2" y="11" width="5" height="3" fill="#f4dfb0" />
    <rect x="3" y="12" width="1" height="2" fill="#b89558" />
    <rect x="5" y="12" width="1" height="2" fill="#b89558" />
  </svg>
);

export const PixelLanternIcon: React.FC<IconProps> = ({ className = 'h-6 w-6' }) => (
  <svg viewBox="0 0 16 16" shapeRendering="crispEdges" className={className}>
    <rect x="7" y="1" width="2" height="2" fill="#4a4e54" />
    <rect x="5" y="3" width="6" height="2" fill="#36393e" />
    <rect x="4" y="5" width="8" height="7" fill="#36393e" />
    <rect x="5" y="5" width="6" height="7" fill="#f5a638" />
    <rect x="6" y="6" width="4" height="5" fill="#ffe28a" />
    <rect x="7" y="7" width="2" height="3" fill="#fff9db" />
    <rect x="4" y="12" width="8" height="2" fill="#292c30" />
  </svg>
);
