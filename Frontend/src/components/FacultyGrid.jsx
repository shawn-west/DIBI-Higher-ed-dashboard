import FacultyCard from "./FacultyCard";
import "./GlobalComponents.css"
import "./FacultyGrid.css";

function FacultyGrid({researchers}) {
    return (
        <div className="row g-1 row-cols-1 row-cols-md-2 row-cols-lg-3 facultGrid">
            {researchers.map(person =>
                <div className="col" key={person.Researcher_ID}>
                    <FacultyCard person={person} />
                </div>
            )}
        </div>
    )
}

export default FacultyGrid;   