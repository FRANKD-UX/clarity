import { createContext, useContext } from 'react'

export interface DemoStatus { demo: boolean; noteLimit: number }
export const DemoContext = createContext<DemoStatus>({ demo: false, noteLimit: 20000 })
export const useDemo = () => useContext(DemoContext)
