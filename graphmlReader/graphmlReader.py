from paraview.util.vtkAlgorithm import *
from networkx import *


class Net:

    def __init__(self, fname: str):
        assert (".graphml" in fname)
        self.net = read_graphml(fname)

    @property
    def net(self):
        return self._net

    @net.setter
    def net(self, netin):
        self._net = netin

    def readConns(self):
        for u, v, data in self.net.edges(data=True):
            yield (int(u[1:]), int(v[1:]))

    def readCoords(self):
        for p, data in self.net.nodes(data=True):
            yield (int(p[1:]), data)


# def createModifiedCallback(anobject):
#     import weakref
#     weakref_obj = weakref.ref(anobject)
#     anobject = None
#
#     def _markmodified(*args, **kwars):
#         o = weakref_obj()
#         if o is not None:
#             o.Modified()
#
#     return _markmodified


@smproxy.reader(name="PythonGraphmlReader", label="Spatial graph reader(graphml)",
                extensions="graphml", file_description="GraphML files")
class SpatialGraphReader(VTKPythonAlgorithmBase):
    """
     Reading graphml into point and lines with pos{X,Y,Z} as coords
    """

    def __init__(self):
        super().__init__(nInputPorts=0, nOutputPorts=1, outputType='vtkUnstructuredGrid')
        self._filename = None
        from vtkmodules.vtkCommonDataModel import vtkUnstructuredGrid
        self._mesh = vtkUnstructuredGrid()

    def _get_raw_data(self, outInfo):
        if self._filename is None:
            # Note, exceptions are totally fine!
            raise RuntimeError("No filename specified")

        n = Net(self._filename)

        self._build_lines(n.readConns(), outInfo)
        self._build_nodes(n.readCoords(), outInfo)
        self._fill_nodes_data(n.readCoords(), 'pore-radius', outInfo)
        self._fill_lines_data(n.readConns())

    @smproperty.stringvector(name="FileName")
    @smdomain.filelist()
    @smhint.filechooser(extensions="graphml", file_description="Graphml files")
    def SetFileName(self, name):
        """Specify filename for the file to read."""
        if self._filename != name:
            self._filename = name
            self.Modified()

    def RequestData(self, request, inInfo, outInfo):
        self._get_raw_data(self._mesh)
        print(self._mesh)
        self.GetOutputData(outInfo, 0).ShallowCopy(self._mesh)
        print(self.GetOutputData(outInfo, 0))
        return 1

    def RequestInformation(self, request, inInfo, outInfo):
        outI0 = outInfo.GetInformationObject(0)
        print(outI0)
        return 1

    def _build_nodes(self, n, outInfo):
        from vtkmodules.vtkCommonCore import vtkPoints
        pts = vtkPoints()
        for pt in n:
            pts.InsertPoint(pt[0], pt[1]["posX"], pt[1]["posY"], pt[1]["posZ"])
        outInfo.SetPoints(pts)

    def _build_lines(self, g, outInfo):
        from vtkmodules.vtkCommonCore import vtkIdList
        from vtkmodules.util.vtkConstants import VTK_LINE
        ids = vtkIdList()
        for elt in g:
            ids.InsertNextId(elt[0])
            ids.InsertNextId(elt[1])
            outInfo.InsertNextCell(VTK_LINE, 2, (elt[0], elt[1]))

    def _fill_lines_data(self, g):
        pass
        # from vtkmodules.vtkCommonCore import vtkFloatArray
        # value = vtkFloatArray()
        # value.SetName('test')
        # for u,v,datra in g:
        #     # if name in pt[1].keys():
        #     value.InsertValue(pt[0], float(pt[1][name]))
        # outInfo.GetPointData().AddArray(value)


    def _fill_nodes_data(self, n, name, outInfo):
        # pass
        from vtkmodules.vtkCommonCore import vtkFloatArray
        value = vtkFloatArray()
        value.SetName(name)
        for pt in n:
            # if name in pt[1].keys():
            print(float(pt[1][name]))
            value.InsertValue(pt[0], float(pt[1][name]))
        outInfo.GetPointData().AddArray(value)
