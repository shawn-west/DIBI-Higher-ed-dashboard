import { useState } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import Header from './components/Header'
import SearchBar from './components/SearchBar'
import './App.css'
import FacultyGrid from './components/FacultyGrid'
import FilterSection from './components/FilterSection'
import researchData from '../../Backend/researchers.json'
import { useEffect } from 'react'


function App() {

  const [researchers, setResearchers] = useState([]);
  useEffect(() => {setResearchers(researchData)}, []);
  const [search, setSearch] = useState("");
  const searchBarResults = researchers.filter(person => person["Name"].toLowerCase().includes(search.toLowerCase()));
  const [checkbox_items, setCheckbox] = useState([]);
  const checkBoxResults = searchBarResults.filter(person =>
    checkbox_items.length === 0 ||
    checkbox_items.some(item =>
        person[label]?.toLowerCase() === item.toLowerCase()
    )
);


  /*
  useEffect(() => {
  async function getResearchers() {
    const response = await fetch(
      "https://dibi-azure-backend-hsbrbcfjc9gxcyca.westus2-01.azurewebsites.net/api/researchers"
    );

    const researcher = await response.json();
    setResearchers(researcher);
  }

  getResearchers();
}, []);
 */
  /*
  console.log(researchers);
  console.log(researchers[0]?.Other_tags);
  console.log(typeof researchers[0]?.Other_tags);
  console.log(Array.isArray(researchers[0]?.Other_tags));
 */
  return (
  <>

    
    <Header></Header>
    <SearchBar search={search} setSearch={setSearch}></SearchBar>
    <FilterSection researchers={researchers} checkbox_items={checkbox_items} setCheckbox={setCheckbox}></FilterSection>
    <FacultyGrid researchers={checkBoxResults} />
  </>
  )
}

export default App;