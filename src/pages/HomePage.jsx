import React from 'react';
import { motion } from 'framer-motion';
import VideoInputSection from '../components/VideoInputSection';
import SettingsPanel from '../components/SettingsPanel';

const HomePage = (props) => {
    return (
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="p-8 max-w-7xl mx-auto flex gap-8 h-[calc(100vh-80px)] overflow-hidden">
            <VideoInputSection {...props} />
            <SettingsPanel {...props} />
        </motion.div>
    );
};

export default HomePage;
