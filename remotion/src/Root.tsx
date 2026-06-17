import React from 'react';
import { Composition } from 'remotion';

const HelloWorld: React.FC = () => {
  return (
    <div style={{ flex: 1, backgroundColor: 'white', display: 'flex', justifyContent: 'center', alignItems: 'center', fontSize: 100 }}>
      Hello Remotion from Clipping YT!
    </div>
  );
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="HelloWorld"
        component={HelloWorld}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
