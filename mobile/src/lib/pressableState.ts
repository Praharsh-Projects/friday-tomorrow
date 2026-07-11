export function isHovered(state: { pressed: boolean }): boolean {
  return 'hovered' in state && state.hovered === true;
}
