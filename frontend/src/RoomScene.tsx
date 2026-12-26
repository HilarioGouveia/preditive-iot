import { Canvas } from '@react-three/fiber'
import { ContactShadows, Environment, OrbitControls, Text } from '@react-three/drei'
import { Suspense, useEffect, useMemo, useRef } from 'react'
import { useAnimations, useGLTF } from '@react-three/drei'
import { SkeletonUtils } from 'three-stdlib'
import type { Group } from 'three'
import type { Scenario } from './data'

function StudentAvatar({position}: {position:[number,number,number]}) {
 const root=useRef<Group>(null)
 const {scene,animations}=useGLTF('/models/student.glb')
 const model=useMemo(()=>SkeletonUtils.clone(scene),[scene])
 const {actions}=useAnimations(animations,root)
 useEffect(()=>{const sit=actions.sit_desk ?? actions.sit; sit?.reset().fadeIn(.2).play(); return ()=>{sit?.fadeOut(.15)}},[actions])
 return <group ref={root} position={position} rotation={[0,Math.PI,0]} scale={.82}><primitive object={model}/></group>
}
function Desk({ position, occupied, i }: { position:[number,number,number]; occupied:boolean; i:number }) {
  return <group position={position}>
    <mesh position={[0,.75,0]} castShadow><boxGeometry args={[1.08,.12,.68]}/><meshStandardMaterial color="#b4865e" roughness={.7}/></mesh>
    {[[-.43,.36,-.23],[.43,.36,-.23],[-.43,.36,.23],[.43,.36,.23]].map((p,j)=><mesh key={j} position={p as [number,number,number]}><boxGeometry args={[.06,.72,.06]}/><meshStandardMaterial color="#65758a"/></mesh>)}
    {occupied && i===5 && <StudentAvatar position={[0,0,1]}/>}
  </group>
}
function Sensor({position,color,label}: {position:[number,number,number];color:string;label:string}) {return <group position={position}><mesh castShadow><sphereGeometry args={[.12,16,16]}/><meshStandardMaterial color={color} emissive={color} emissiveIntensity={.4}/></mesh><Text position={[0,-.23,0]} fontSize={.12} color="#b9c7d8" anchorX="center">{label}</Text></group>}
function Scene({data}: {data:Scenario}) {
 const occupied=!!data.predicted_occupancy
 return <>
  <ambientLight intensity={1.25}/><directionalLight position={[-4,8,5]} intensity={2.3} castShadow shadow-mapSize-width={1024} shadow-mapSize-height={1024}/>
  <group position={[0,-.45,0]}>
   <mesh receiveShadow position={[0,0,0]}><boxGeometry args={[10,.2,7]}/><meshStandardMaterial color="#263342" roughness={.85}/></mesh>
   <mesh position={[0,1.7,-3.5]}><boxGeometry args={[10,3.2,.15]}/><meshStandardMaterial color="#364556"/></mesh>
   <mesh position={[-5,1.7,0]}><boxGeometry args={[.15,3.2,7]}/><meshStandardMaterial color="#303f50"/></mesh>
   <mesh position={[5,1.7,0]}><boxGeometry args={[.15,3.2,7]}/><meshStandardMaterial color="#303f50"/></mesh>
   <mesh position={[0,3.3,-1]}><boxGeometry args={[10,.15,5]}/><meshStandardMaterial color="#202b39"/></mesh>
   <mesh position={[0,1.65,-3.39]}><boxGeometry args={[2.8,1.12,.04]}/><meshStandardMaterial color="#203b48" emissive="#10252a"/></mesh>
   <Text position={[0,1.66,-3.35]} fontSize={.25} color="#85d4c2" anchorX="center">SALA 3D · IOT</Text>
   {[-2.65,-.9,.9,2.65].map((x,i)=><mesh key={i} position={[x,2.98,.2]}><boxGeometry args={[1.25,.1,.28]}/><meshStandardMaterial color="#d7dddb" emissive="#fff4cf" emissiveIntensity={.55}/></mesh>)}
   {[-3,-1,1,3].flatMap((x,row)=>[-1.9,-.35,1.2].map((z,col)=><Desk key={`${row}-${col}`} position={[x,0,z]} occupied={occupied} i={row+col}/>) )}
   <group position={[4.15,2.35,-3.2]}><mesh><boxGeometry args={[1.25,.5,.45]}/><meshStandardMaterial color={data.relay_on?'#527e78':'#596374'}/></mesh><mesh position={[0,-.39,.02]}><boxGeometry args={[.28,.06,.08]}/><meshStandardMaterial color={data.relay_on?'#6be2ae':'#667386'}/></mesh><Text position={[0,.42,0]} fontSize={.13} color="#c4d0dc" anchorX="center">HVAC · {data.hvac_mode==='ACTIVE_ON'?'ATIVO':'ECO'}</Text></group>
   <Sensor position={[-4.5,2.55,-3.25]} color="#61d6ae" label="DHT22"/><Sensor position={[4.5,2.55,2.7]} color="#f2c66d" label="PIR"/><Sensor position={[-4.55,2.4,2.7]} color="#6bb8e7" label="LDR"/><Sensor position={[0,2.35,3.25]} color="#bd91e8" label="ESP32"/>
   <group position={[0,2.8,0]}><mesh><boxGeometry args={[1.35,.1,.55]}/><meshStandardMaterial color="#47566a"/></mesh><Text position={[0,.17,0]} fontSize={.12} color="#c4d0dc" anchorX="center">CO₂ EST.</Text></group>
  </group>
  <ContactShadows position={[0,-.36,0]} opacity={.28} scale={13} blur={2.5}/><Environment preset="city"/>
 </>
}
export default function RoomScene({data,top}: {data:Scenario;top:boolean}) {return <Canvas shadows dpr={[1,1.6]} camera={{position:top?[0,10,.1]:[8,7,10],fov:38}} gl={{antialias:true}}><Suspense fallback={null}><Scene data={data}/></Suspense><OrbitControls makeDefault minDistance={7} maxDistance={20} maxPolarAngle={Math.PI/2.05} target={[0,1,0]}/></Canvas>}
