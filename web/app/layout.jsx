import '@xyflow/react/dist/style.css'
import './style.css'

export const metadata={title:'RepoMind · Code intelligence',description:'Explore Python dependencies and trace changes.'}
export default function Layout({children}) {
  return <html lang="en"><body>{children}</body></html>
}
