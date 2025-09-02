import vtk
from vtkmodules.numpy_interface import dataset_adapter as dsa
import numpy as np
from vtkmodules.util.vtkConstants import VTK_QUAD, VTK_HEXAHEDRON


class Transformation:
    rotation: np.ndarray
    translation: np.ndarray


# for test only
def gen_box(Lx, Ly, Lz):
    np.random.seed(1)
    off = np.random.randn(1, 3)
    pts = []
    x,y,z = np.meshgrid(np.linspace(0,Lx,10),np.linspace(0,Ly,10),np.linspace(0,Lz,10))
    for i in range(x.shape[0]):
        for j in range(x.shape[1]):
            for k in range(x.shape[2]):
                pts.append(np.asarray([x[i,j,k], y[i,j,k], z[i,j,k]]))

    # pts = [np.asarray([0, 0, 0])]
    # pts.append(np.asarray([Lx, 0, 0]))
    # pts.append(np.asarray([0, Ly, 0]))
    # pts.append(np.asarray([Lx, Ly, 0]))
    # pts.extend([[pt[0], pt[1], pt[2] + Lz] for pt in pts])

    return (np.asarray(pts), off)


# for test only
def rotate_box(angles, pts):
    a = angles[0]
    R1 = np.matrix([[1., 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    a = angles[1]
    R2 = np.matrix([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    a = angles[2]
    R3 = np.matrix([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])

    print(f"rotation {R3 * R2 * R1}")

    return np.asarray((R3 * R2 * R1 * pts.transpose()).transpose())


# utils
def origin_bounding_box(pts):
    pt0 = pts[np.argmin(pts, axis=0), :]
    pt1 = pts[np.argmax(pts, axis=0), :]

    return (pts[0], pt0, pt1)


def local_frame(pts):
    ori, vmin, vmax = origin_bounding_box(pts)
    assert ((ori == np.asarray([0, 0, 0])).all())
    u = pts[1]
    v = u
    for pt in pts[2:]:
        if (np.abs(np.dot(u, pt)) < 0.0001):
            v = pt
            break

    return (u, v, np.cross(u, v))


if __name__ == "__main__":

    # generate random points in a box Lx, Ly, Lz
    np.random.seed(1)
    Lx, Ly, Lz = (2, 5, 8)
    pts, off = gen_box(Lx, Ly, Lz)
    print(f"Offseting of {off}")
    print(f"Original pts : {pts}")
    angles = np.random.randn(1, 3)
    pts = rotate_box(np.asarray([-np.pi/6, np.pi / 3, np.pi / 4]), pts)
    print(f"Rotated pts : {pts}")
    pts[:, 0] += off[0][0]
    pts[:, 1] += off[0][1]
    pts[:, 2] += off[0][2]
    print(f"Translated pts : {pts}")

    # find bounding box
    org, vmin, vmax = origin_bounding_box(pts)
    print(f"Bounding box is {org}, {vmin}, {vmax}")


    # gen vtu from that
    input = vtk.vtkUnstructuredGrid()
    vpts = vtk.vtkPoints()
    for i in range(pts.shape[0]):
        vpts.InsertNextPoint(pts[i,0],pts[i,1],pts[i,2])
    for i in range(9):
        for j in range(9):
            for k in range(9):
                hex = vtk.vtkHexahedron()
                ids = hex.GetPointIds()
                ids.SetId(0,i+j*10+k*100)
                ids.SetId(1,i+j*10+k*100 + 1)
                ids.SetId(2,i+j*10+k*100 + 100+1)
                ids.SetId(3,i+j*10+k*100 + 100)
                ids.SetId(4,i+j*10+k*100 + 10)
                ids.SetId(5,i+j*10+k*100 + 10+1)
                ids.SetId(6,i+j*10+k*100 + 100+10+1)
                ids.SetId(7,i+j*10+k*100 + 100+10)
                input.InsertNextCell(vtk.VTK_HEXAHEDRON,ids)

    input.SetPoints(vpts)
    writer = vtk.vtkXMLUnstructuredGridWriter()
    writer.SetFileName("./input.vtu")
    writer.SetInputData(input)
    writer.Update()
    writer.Write()

    # Transformation
    t = Transformation()
    t.translation = org
    pts -= t.translation
    print(f"Un-translated pts : {pts}")
    u, v, w = local_frame(pts)

    # find rotation R = U sig V
    # absolute value only https://en.wikipedia.org/wiki/Rotation_matrix
    t.rotation = np.matrix([u / np.linalg.norm(u), v / np.linalg.norm(v), w / np.linalg.norm(w)]).transpose()
    print(f"R {t.rotation}")
    print(f"theta {np.acos(.5 * (np.trace(t.rotation) - 1)) * 180 / np.pi}")

    pts = (t.rotation.transpose() * pts.transpose()).transpose()
    pts[np.abs(pts)<1e-15] = 0.
    print(f"Un-rotated pts : {pts}")

    # in a mesh
    output = vtk.vtkUnstructuredGrid()
    vpts = vtk.vtkPoints()
    for i in range(pts.shape[0]):
        vpts.InsertNextPoint(pts[i,0],pts[i,1],pts[i,2])
    output.SetPoints(vpts)
    output.SetCells(VTK_HEXAHEDRON,input.GetCells())
    writer.SetFileName("./output.vtu")
    writer.SetInputData(output)
    writer.Update()
    writer.Write()
