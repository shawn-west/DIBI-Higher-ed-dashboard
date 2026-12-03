import FilterSelection from "./FilterSelection"
import {useState} from "react";
import './FilterSection.css'
function FilterSection({researchers,checkbox_items, setCheckbox}) {
    const [click, setClick] = useState(false)
    const universities = [...new Set(researchers.map(person => person.University).filter(university => university != null))]
    const expertise = [...new Set(researchers.flatMap(person => (person.Expertise_categories ?? "").split(",").map(expertise => expertise.trim()).filter(Boolean)))]
    
    const dibi_pilar = [...new Set(researchers.flatMap(person => person.Dibi_Pillar).filter(dibi_pilar => dibi_pilar != null))]
    const city = [...new Set(researchers.map(person => person.City).filter(city => city != null))]
    const tags = [...new Set(researchers.flatMap(person => (person.Other_tags ?? "").split(",").map(tag => tag.trim()).filter(Boolean)))]

    function CurrentSelection(id) {
        setClick((prev)=>(prev === id ? null : id))
    }
    return (
            <div className=" filter-container">
                <div>
                    <FilterSelection label={"universities"} options={universities} checkbox_items={checkbox_items} setCheckbox={setCheckbox} isActive={click === "universities"} onToggle={() => CurrentSelection("universities") }></FilterSelection>
                </div>
                <div>
                    <FilterSelection label={"expertise"} options={expertise} checkbox_items={checkbox_items} setCheckbox={setCheckbox} isActive={click === "expertise"} onToggle={() => CurrentSelection("expertise")}></FilterSelection>
                </div>
                <div>
                    <FilterSelection label={"DIBI Pillar"} options={dibi_pilar} checkbox_items={checkbox_items} setCheckbox={setCheckbox} isActive={click=== "DIBI Pillar"} onToggle={() => CurrentSelection("DIBI Pillar")} ></FilterSelection>
                </div>
                <div>
                    <FilterSelection label={"City"} options={city} checkbox_items={checkbox_items} setCheckbox={setCheckbox} isActive={click=== "City"} onToggle={() => CurrentSelection("City")}></FilterSelection>
                </div>
                <div>
                    <FilterSelection label={"tag"} options={tags} checkbox_items={checkbox_items} setCheckbox={setCheckbox} isActive={click=== "tag"} onToggle={() => CurrentSelection("tag")}></FilterSelection>
                </div>
            </div>

    )
}

export default FilterSection
