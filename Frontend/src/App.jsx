import { useState } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import Header from './components/Header'
import SearchBar from './components/SearchBar'
import './App.css'
import FacultyGrid from './components/FacultyGrid'
import FilterSection from './components/FilterSection'
import FacultyDetails from './components/FacultyDetails'
import researchData from '../../Backend/researchers_with_id.json'
import { useEffect } from 'react'


function App() {

  const [researchers, setResearchers] = useState([]);
  const [selectedPerson, setClick] = useState(null);
  useEffect(() => {setResearchers(researchData)}, []);
  const [search, setSearch] = useState("");
  const searchBarResults = researchers.filter(person => person["Name"].toLowerCase().includes(search.toLowerCase()));
  const [checkbox_items, setCheckbox] = useState({});
  const normalize = value =>
    (value ?? "")
        .toLowerCase()
        .trim()
        .replace(/\s+/g, " ");
  const checkBoxResults = searchBarResults.filter(person =>
    Object.entries(checkbox_items).every(([column, selected]) =>
        selected.length === 0 ||
        selected.some(item =>
            normalize(person[column]) === normalize(item)
        )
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
 
  return (
  <>

    
    <Header></Header>
    <SearchBar search={search} setSearch={setSearch}></SearchBar>
    <FilterSection researchers={researchers} checkbox_items={checkbox_items} setCheckbox={setCheckbox}></FilterSection>
    <FacultyGrid researchers={checkBoxResults} setClick={setClick}/>
    <FacultyDetails selectedPerson={selectedPerson} setClick={setClick}/>
  </>
  )
}

export default App;