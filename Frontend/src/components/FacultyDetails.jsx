import "./FacultyDetails.css";

function FacultyDetails({ selectedPerson, setClick }) {

    if (!selectedPerson) return null;

    return (
        <div className="offcanvas offcanvas-end show faculty-details"
            tabIndex="-1"
            aria-labelledby="drawerExampleLabel">

            <div className="offcanvas-header">
                <h2 id="drawerExampleLabel">
                    {selectedPerson.Name}
                </h2>

                <button
                    type="button"
                    className="btn-close"
                    onClick={() => setClick(null)}
                    aria-label="Close"
                />
            </div>

            <div className="offcanvas-body">

                <p className="inner_dialog_element">
                    <strong>Title</strong><br/>
                    {selectedPerson.Title}
                </p>

                <p className="inner_dialog_element">
                    <strong>Email</strong><br/>
                    <a href={`mailto:${selectedPerson.Email}`}>
                        {selectedPerson.Email}
                    </a>
                </p>

                <p className="inner_dialog_element">
                    <strong>University</strong><br/>
                    <span className="badge bg-secondary">
                        {selectedPerson.University}
                    </span>
                </p>

                <p className="inner_dialog_element">
                    <strong>City</strong><br/>
                    {selectedPerson.City}
                </p>

                <p className="inner_dialog_element">
                    <strong>State</strong><br/>
                    {selectedPerson.State_}
                </p>

                <p className="inner_dialog_element">
                    <strong>Expertise Categories</strong><br/>
                    {selectedPerson.Expertise_categories}
                </p>

                <p className="inner_dialog_element">
                    <strong>DIBI Pillar</strong><br/>
                    <span className="badge bg-primary">
                        {selectedPerson.Dibi_Pillar}
                    </span>
                </p>

                <p className="inner_dialog_element">
                    <strong>Other Tags</strong><br/>
                    {selectedPerson.Other_tags}
                </p>

                <p className="inner_dialog_element">
                    <strong>Key Terms</strong><br/>
                    {selectedPerson.Key_terms}
                </p>

                <p className="inner_dialog_element">
                    <strong>Biography</strong><br/>
                    {selectedPerson.BIO}
                </p>

            </div>
        </div>
    );
}

export default FacultyDetails;
