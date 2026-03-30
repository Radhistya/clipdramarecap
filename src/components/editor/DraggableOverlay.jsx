import React, { useState, useRef, useEffect } from 'react';
import { Move, Maximize2, Trash2, Type, Image as ImageIcon } from 'lucide-react';

const DraggableOverlay = ({ children, x, y, scale, onUpdate, id, isSelected, onSelect }) => {
    const [dragging, setDragging] = useState(false);
    const [rel, setRel] = useState({ x: 0, y: 0 }); // Relation between click and top-left
    const ref = useRef(null);

    const onMouseDown = (e) => {
        if (e.button !== 0) return;
        setDragging(true);
        onSelect(id);
        
        const parent = e.currentTarget.parentElement.getBoundingClientRect();
        const pos = e.currentTarget.getBoundingClientRect();
        
        setRel({
            x: e.pageX - pos.left,
            y: e.pageY - pos.top
        });
        e.stopPropagation();
        e.preventDefault();
    };

    const onMouseMove = (e) => {
        if (!dragging) return;
        
        const parent = ref.current.parentElement.getBoundingClientRect();
        
        let newX = ((e.pageX - rel.x - parent.left) / parent.width) * 100;
        let newY = ((e.pageY - rel.y - parent.top) / parent.height) * 100;
        
        // Clamping
        newX = Math.max(0, Math.min(newX, 90));
        newY = Math.max(0, Math.min(newY, 90));
        
        onUpdate(id, { x: newX, y: newY });
    };

    const onMouseUp = () => {
        setDragging(false);
    };

    useEffect(() => {
        if (dragging) {
            window.addEventListener('mousemove', onMouseMove);
            window.addEventListener('mouseup', onMouseUp);
        } else {
            window.removeEventListener('mousemove', onMouseMove);
            window.removeEventListener('mouseup', onMouseUp);
        }
        return () => {
            window.removeEventListener('mousemove', onMouseMove);
            window.removeEventListener('mouseup', onMouseUp);
        };
    }, [dragging]);

    return (
        <div 
            ref={ref}
            onMouseDown={onMouseDown}
            style={{ 
                left: `${x}%`, 
                top: `${y}%`, 
                transform: `scale(${scale})`,
                zIndex: isSelected ? 50 : 10
            }}
            className={`absolute flex group cursor-move select-none transition-shadow ${isSelected ? 'ring-2 ring-violet-500 rounded-lg shadow-[0_0_20px_rgba(139,92,246,0.3)]' : 'hover:ring-1 hover:ring-white/30'}`}
        >
            {children}
            
            {isSelected && (
                <div className="absolute -top-10 left-1/2 -translate-x-1/2 flex items-center gap-1 bg-slate-900 border border-white/10 rounded-lg p-1 shadow-2xl">
                    <button 
                        className="p-1.5 hover:bg-white/10 rounded text-slate-400 hover:text-white"
                        title="Resize Scale Up"
                        onClick={(e) => { e.stopPropagation(); onUpdate(id, { scale: scale + 0.1 }); }}
                    >
                        <Maximize2 size={12} />
                    </button>
                    <button 
                        className="p-1.5 hover:bg-white/10 rounded text-slate-400 hover:text-white"
                        title="Resize Scale Down"
                        onClick={(e) => { e.stopPropagation(); onUpdate(id, { scale: Math.max(0.1, scale - 0.1) }); }}
                    >
                        <div className="w-2 h-0.5 bg-current" />
                    </button>
                    <div className="w-[1px] h-4 bg-white/10 mx-1" />
                    <button 
                        className="p-1.5 hover:bg-red-500/20 rounded text-red-500"
                        onClick={(e) => { e.stopPropagation(); onUpdate(id, { delete: true }); }}
                    >
                        <Trash2 size={12} />
                    </button>
                </div>
            )}
        </div>
    );
};

export default DraggableOverlay;
