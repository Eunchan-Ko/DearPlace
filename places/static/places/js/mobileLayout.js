export function checkMobileState(currentHeight) {
    const isMobile = window.innerWidth < 1024;
    let bottomSheetHeight = currentHeight;
    
    if (!isMobile) {
        bottomSheetHeight = 0;
    } else if (bottomSheetHeight === 0) {
        bottomSheetHeight = Math.round(window.innerHeight * 0.45);
    }
    
    return { isMobile, bottomSheetHeight };
}

export function calculateNewSheetHeight(startY, currentY, startHeight) {
    const deltaY = startY - currentY;
    const minHeight = 120;
    const maxHeight = Math.round(window.innerHeight * 0.85);
    return Math.max(minHeight, Math.min(maxHeight, startHeight + deltaY));
}
